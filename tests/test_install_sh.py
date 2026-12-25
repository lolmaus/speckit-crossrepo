import json
import re
from importlib.metadata import version
from zipfile import ZipFile

import yaml
from specify_cli.extensions import ExtensionManager

from scripts.dev.workspace import CHECK, ROOT, init, install, run


def test_community_manifest():
    manifest = yaml.safe_load((ROOT / "extension.yml").read_text())
    extension = manifest["extension"]
    assert re.fullmatch("[a-z][a-z0-9-]*", extension["id"])
    assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", extension["version"])
    assert 0 < len(extension["description"]) < 200
    assert 2 <= len(set(manifest["tags"])) == len(manifest["tags"]) <= 5
    assert all(tag == tag.lower() for tag in manifest["tags"])
    commands = manifest["provides"]["commands"]
    assert {item["file"] for item in commands} == {
        str(path.relative_to(ROOT)) for path in (ROOT / "commands").glob("*.md")
    }
    for item in commands:
        header, body = (ROOT / item["file"]).read_text().split("---\n", 2)[1:]
        assert yaml.safe_load(header)["description"]
        assert body.strip()


def test_install_from_tag_archive(tmp_path):
    central = tmp_path / "operations"
    member = tmp_path / "maps"
    init(central)
    init(member)
    # GitHub wraps the tracked files in a single directory.
    release = yaml.safe_load((ROOT / "extension.yml").read_text())["extension"][
        "version"
    ]
    archive = tmp_path / f"v{release}.zip"
    with ZipFile(archive, "w") as package:
        for path in run(ROOT, "git", "ls-files", "-z").split("\0")[:-1]:
            package.write(ROOT / path, f"speckit-crossrepo-{release}/{path}")
    manager = ExtensionManager(central)
    manager.install_from_zip(
        archive,
        version("specify-cli"),
        expected_id="crossrepo",
        expected_version=release,
    )
    ext = central / ".specify/extensions/crossrepo"
    for name in ("README.md", "LICENSE", "LICENSE.multirepo", "install.sh"):
        assert (ext / name).read_bytes() == (ROOT / name).read_bytes()
    assert not (ext / ".agents").exists()
    registry = central / ".specify/extensions/.registry"
    before = registry.read_bytes()
    run(central, "bash", ext / "install.sh", "central", ".")
    assert registry.read_bytes() == before
    run(central, "bash", ext / "install.sh", "member", member)
    run(member, "python3", ext / "scripts/python/check.py", "--member")
    run(central, "python3", CHECK)
    (central / ".specify/workspace.yml").write_text(
        'schema_version: "1.0"\nworkspace: {id: atlas, name: Atlas}\n'
        "members: [{id: maps, path: ../maps}]\n"
    )
    result = run(
        central,
        "specify",
        "workflow",
        "run",
        "multirepo-check",
        "-i",
        "dispatch=external",
        "--json",
    )
    state = (
        central
        / ".specify/workflows/runs"
        / json.loads(result)["run_id"]
        / "state.json"
    )
    output = json.loads(state.read_text())["step_results"]["check"]["output"]
    assert output["waves"] == [["maps"]]
    assert output["members"][0]["status"] == "ready"


def test_central_install_and_repair(tmp_path):
    project = tmp_path / "central specs"
    init(project)
    install(project)
    config = project / ".specify"
    ext = config / "extensions/crossrepo"
    assert (project / ".claude/skills/speckit-crossrepo-check/SKILL.md").is_file()
    assert (project / ".claude/skills/speckit-crossrepo-prepare/SKILL.md").is_file()
    assert (project / ".claude/skills/speckit-crossrepo-iterate/SKILL.md").is_file()
    settings = ext / "crossrepo-config.yml"
    assert yaml.safe_load(settings.read_text()) == {
        "base_branch": "",
        "member_bases": {},
    }
    settings.write_text("base_branch: trunk\n")
    assert not (config / "extensions/multirepo").exists()
    assert not any(
        (ext / name).exists()
        for name in [
            "tests",
            ".agents",
            "AGENTS.md",
            ".git",
            ".venv",
            "ROADMAP.md",
            "scripts/dev",
        ]
    )
    assert not yaml.safe_load((config / "extensions.yml").read_text())["hooks"].get(
        "after_tasks"
    )
    run(project, "python3", CHECK)
    companion = config / "workflows/crossrepo/workflow.yml"
    companion.write_text(companion.read_text() + "# drift\n")
    assert "crossrepo/workflow.yml" in run(project, "python3", CHECK, ok=False)
    step = config / "workflows/steps/multirepo-implement"
    (step / "tasks.py").write_text("# stale code with the same version\n")
    assert "tasks.py" in run(project, "python3", CHECK, ok=False)
    prepare = ext / "scripts/python/prepare.py"
    assert "tasks.py" in run(project, "python3", prepare, ok=False)
    (step / "tasks.py").unlink()
    assert "tasks.py" in run(project, "python3", CHECK, ok=False)
    flow = config / "workflows/multirepo/workflow.yml"
    flow.write_text(flow.read_text() + "# drift\n")
    assert "workflow.yml" in run(project, "python3", CHECK, ok=False)
    install(project)
    run(project, "python3", CHECK)
    assert settings.read_text() == "base_branch: trunk\n"
    hooks = yaml.safe_load((config / "extensions.yml").read_text())["hooks"]
    assert [hook["command"] for hook in hooks["after_plan"]] == [
        "speckit.crossrepo.impact"
    ]
    registry = step.parent / "step-registry.json"
    data = json.loads(registry.read_text())
    del data["steps"]["multirepo-implement"]
    registry.write_text(json.dumps(data))
    assert "multirepo-implement" in run(project, "python3", CHECK, ok=False)


def test_split_hook_blocks_install_and_check(tmp_path):
    project = tmp_path / "central"
    init(project)
    config = project / ".specify/extensions.yml"
    entry = {
        "command": "speckit.multirepo.tasks",
        "extension": "multirepo",
        "optional": False,
    }

    def configure():
        config.write_text(yaml.safe_dump({"hooks": {"after_tasks": [entry]}}))
        return config.read_bytes()

    before = configure()
    assert "speckit.multirepo.tasks" in install(project, ok=False)
    assert config.read_bytes() == before
    assert not (project / ".specify/extensions/crossrepo").exists()
    entry["enabled"] = False
    configure()
    install(project)
    run(project, "python3", CHECK)
    entry["enabled"] = True
    before = configure()
    assert "speckit.multirepo.tasks" in run(project, "python3", CHECK, ok=False)
    assert config.read_bytes() == before


def test_member_installs_only_upstream_once(tmp_path):
    project = tmp_path / "member"
    init(project)
    (project / "AGENTS.md").write_text("# Local guidance\n")
    for _ in range(2):
        install(project, "member")
    assert (project / ".claude/skills/speckit-multirepo-implement/SKILL.md").is_file()
    assert not (project / ".specify/extensions/crossrepo").exists()
    assert not (project / ".specify/workflows/multirepo").exists()
    rules = (project / "AGENTS.md").read_text()
    assert rules.startswith("# Local guidance")
    assert rules.count("SPECKIT-MULTI-REPO:GOVERNANCE START") == 1


def test_reject_wrong_source_and_uninitialized_project(tmp_path):
    project = tmp_path / "central"
    project.mkdir()
    assert ".specify" in install(project, ok=False)
    run(project, "git", "init", "-q")
    (project / ".specify").mkdir()
    install(project, ok=False, CROSSREPO_UPSTREAM=str(project))
    assert not (project / ".specify/extensions/crossrepo").exists()


def test_unregistered_command_is_not_a_working_install(tmp_path):
    project = tmp_path / "central"
    init(project)
    install(project)
    registry = project / ".specify/extensions/.registry"
    data = json.loads(registry.read_text())
    data["extensions"]["crossrepo"]["registered_commands"] = {}
    registry.write_text(json.dumps(data))
    assert "speckit.crossrepo.check" in run(project, "python3", CHECK, ok=False)
