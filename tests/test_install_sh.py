import json

import yaml

from scripts.dev.workspace import CHECK, init, install, run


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
