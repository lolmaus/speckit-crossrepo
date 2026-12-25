"""Check the installed hooks around Spec Kit's two convergence outcomes."""

import json

import yaml

from scripts.dev.sandbox import pack, prepare_packages, refresh
from scripts.dev.workspace import FEATURE, FIXTURES, calls, run, workspace

SCRIPT = ".specify/extensions/crossrepo/scripts/python/convergence.py"
ITERATE = ".specify/extensions/crossrepo/scripts/python/iterate.py"


def test_convergence_hooks_and_open_work(tmp_path):
    central, feature = workspace(tmp_path, "service")
    config = central / ".specify/extensions.yml"
    settings = yaml.safe_load(config.read_text())
    skills = central / ".claude/skills"
    core = (skills / "speckit-converge/SKILL.md").read_text()
    for stage in ("before", "after"):
        event = f"{stage}_converge"
        assert f"hooks.{event}" in core
        (hook,) = settings["hooks"][event]
        assert hook["enabled"] and not hook["optional"]
        assert hook["command"] == f"speckit.crossrepo.{stage}-converge"
        assert (skills / f"speckit-crossrepo-{stage}-converge/SKILL.md").is_file()
    (feature / "plan.md").write_text("# Implementation\n")
    root = feature / "tasks.md"
    member = feature / "tasks/service.md"
    line = "- [X] T001 Implement the service.\n"
    checks = "\n## Verification\n\n- `true`\n"
    member.write_text(line + checks)
    args = ("python3", SCRIPT, "before", "--feature", FEATURE, "--members", "service")
    root.write_text(line + "- [ ] T002 Confirm the browser result.\n")
    assert "T002" in run(central, *args, ok=False)
    root.write_text(line)
    member.write_text(line.replace("[X]", "[ ]") + checks)
    assert "T001" in run(central, *args, ok=False)
    member.write_text("---\nready: false\n---\n" + line + checks)
    assert "hold" in run(central, *args, ok=False)
    member.write_text(line.replace("service", "client") + checks)
    assert "assignment T001" in run(central, *args, ok=False)
    member.write_text(line + "\n## Verification\n")
    assert "Verification" in run(central, *args, ok=False)
    member.write_text(line + checks)
    review = json.loads(run(central, *args))["review"]
    (feature / "plan.md").write_text("# Different implementation\n")
    assert "Inputs changed" in run(
        central,
        "python3",
        SCRIPT,
        "after",
        *args[3:],
        "--review",
        review,
        "--outcome",
        "converged",
        ok=False,
    )
    hook["enabled"] = False
    config.write_text(yaml.safe_dump(settings))
    assert "after_converge" in run(central, *args, ok=False)
    assert not (tmp_path / "calls").exists()


def test_finding_returns_to_owner_and_requires_another_review(tmp_path, monkeypatch):
    central, feature = workspace(tmp_path, "lib", "front", "back")
    monkeypatch.setenv(
        "SPECKIT_INTEGRATION_CLAUDE_EXECUTABLE", str(FIXTURES / "package-worker.sh")
    )
    prepare_packages(tmp_path)
    manifest = central / ".specify/workspace.yml"
    data = yaml.safe_load(manifest.read_text())
    data["members"].append({"id": "installed", "path": "../lib", "depends_on": ["lib"]})
    for member in data["members"][1:3]:
        member["depends_on"] = ["installed"]
    manifest.write_text(yaml.safe_dump(data))
    plan = feature / "plan.md"
    plan.write_text("# Profile names\n")
    root = feature / "tasks.md"
    initial = "## Phase 1: Names\n\n"
    for index, name in enumerate(("lib", "front", "back"), start=1):
        task = f"- [X] T00{index} Implement names in {name}.\n"
        initial += task
        (feature / f"tasks/{name}.md").write_text(
            task + "\n## Verification\n\n- `node check.cjs`\n"
        )
    (tmp_path / "lib/index.cjs").write_text(
        "exports.label = name => name.trim() || 'Guest'"
    )
    assert refresh(tmp_path, pack(tmp_path, "first"), "front", "back") == []
    (tmp_path / "front/app.cjs").write_text(
        "exports.present = require('@demo/contract').label"
    )
    (tmp_path / "back/app.cjs").write_text(
        "exports.present = name => ({label: name === '' ? '' : require('@demo/contract').label(name)})"
    )
    root.write_text(initial)
    (feature / "tasks/installed.md").write_text(
        "## Verification\n\n- `cmp index.cjs ../front/node_modules/@demo/contract/index.cjs`\n- `cmp index.cjs ../back/node_modules/@demo/contract/index.cjs`\n"
    )
    members = ("lib", "front", "back", "installed")
    args = ("--feature", FEATURE, "--members", *members)

    def assess(*post, ok=True):
        return run(
            central,
            "python3",
            SCRIPT,
            "after" if post else "before",
            *args,
            *post,
            ok=ok,
        )

    assert "Include installed" in run(
        central, "python3", SCRIPT, "before", *args[:-1], ok=False
    )
    before = json.loads(assess())
    assert not before["converged"] and set(before["verification"]) == set(members)
    assert not (tmp_path / "calls").exists()
    post = ("--review", before["review"], "--outcome")
    finding = (
        "- [ ] T004 Use the library fallback in back/app.cjs per FR-002 (partial)\n"
    )
    root.write_text(initial + "\n## Phase 2: Convergence\n\n" + finding)
    for outcome in ("tasks_appended", "converged"):
        assert "T004" in assess(*post, outcome, ok=False)
    assert not (tmp_path / "calls").exists()

    step = ("--feature", FEATURE, "--repo", "back", "T004", "--check", "installed")
    approval = json.loads(run(central, "python3", ITERATE, "preview", *step))[
        "approval"
    ]
    run(central, "python3", ITERATE, "cli", *step, "--approved", approval)
    assert calls(tmp_path) == ["back"]
    assert root.read_text().startswith(initial)
    assert finding.replace("[ ]", "[X]") in (feature / "tasks/back.md").read_text()
    run(
        tmp_path / "back",
        "node",
        "-e",
        "require('node:assert/strict').equal(require('./app.cjs').present('').label, 'Guest')",
    )
    assert "review" in assess(*post, "converged", ok=False)
    post = ("--review", json.loads(assess())["review"], "--outcome")
    assert "tasks_appended" in assess(*post, "tasks_appended", ok=False)
    local = tmp_path / "front/node_modules/@demo/contract/index.cjs"
    local.unlink()  # The two consumers may share a package-store inode.
    local.write_text("exports.label = name => name.trim()")
    assert "installed" in assess(*post, "converged", ok=False)
    assert "installed" in assess(ok=False)
    local.write_bytes((tmp_path / "lib/index.cjs").read_bytes())
    original = root.read_bytes()
    post = ("--review", json.loads(assess())["review"], "--outcome")
    assert json.loads(assess(*post, "converged"))["converged"]
    assert root.read_bytes() == original and calls(tmp_path) == ["back"]
