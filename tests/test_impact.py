"""Exercise planning before any member has a task file."""

import json
from pathlib import Path

import yaml

from scripts.dev.workspace import (
    CHECK,
    FEATURE,
    FIXTURES,
    ROOT,
    calls,
    run,
    workflow,
    workspace,
)

CHECKS = {
    "contract": "python3 -m json.tool profile.json",
    "api": "node --check profile.js",
    "edge": "python3 -m json.tool routes.json",
    "web": "node --check src/profile.mjs && node --check mocks/profile.js",
}


def contract_workspace(root):
    central, feature = workspace(root, "contract", "api", "edge", "web")
    manifest = central / ".specify/workspace.yml"
    data = yaml.safe_load(manifest.read_text())
    contract, api, edge, web = data["members"]
    api["constitution"] = "rules/services.md"
    edge.update(depends_on=[], communicates_with=["api"])
    web.update(depends_on=[], communicates_with=["edge"])
    data["members"].append(
        {"id": "audit", "path": contract["path"], "depends_on": ["contract"]}
    )
    manifest.write_text(yaml.safe_dump(data))
    (central / ".specify/feature.json").write_text(
        json.dumps({"feature_directory": FEATURE})
    )
    (central / "AGENTS.md").write_text(
        "# Shared rules\n\nKeep the endpoint backwards compatible. "
        "For documentation, read `docs/style.md` and use `.agents/skills/docs/SKILL.md` in the central repository.\n"
    )
    for name, text in {
        "docs/style.md": "Use a response example.",
        ".agents/skills/docs/SKILL.md": "Show how to handle a missing field.",
        "rules/services.md": "Keep authorization on the handler.",
        ".specify/memory/constitution.md": "Keep the old client working.",
    }.items():
        file = central / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text + "\n")

    # The gateway filters fields. The browser validates the wire format independently.
    for name, text in {
        "contract/profile.json": '{"GET /profile":{"name":"string"}}',
        "api/profile.js": 'const schema = require("@demo/contract");\nrouter.get("/profile", auth, profile);',
        "edge/routes.json": '{"GET /profile":{"service":"api","allow":["name"]}}',
        "web/src/profile.mjs": 'const user = await fetch("/profile").then(r => r.json());\nvalidate(user, {name: "string"});',
        "web/mocks/profile.js": 'mock.get("/profile", () => ({name: "Ada"}));',
    }.items():
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text + "\n")
    for name, command in CHECKS.items():
        member = root / name
        with (member / "AGENTS.md").open("a") as out:
            out.write(f"\nRun `{command}` before reporting success.\n")
        (member / ".specify/memory/constitution.md").write_text(
            f"Keep the {name} tests offline.\n"
        )
    (feature / "spec.md").write_text(
        "# Profile time zone\n\nShow the user's time zone on their profile. "
        "Hide the label when the time zone is unavailable.\n"
    )
    (feature / "plan.md").write_text(
        "# Profile time zone\n\nAdd an optional `timeZone` string to `GET /profile`. "
        "Document the response and display it in the browser.\n"
    )
    return central, feature


def test_after_plan_includes_runtime_consumers_before_tasks(tmp_path):
    central, feature = contract_workspace(tmp_path)
    hooks = yaml.safe_load((central / ".specify/extensions.yml").read_text())["hooks"]
    assert [
        entry["command"]
        for entry in hooks["after_plan"]
        if entry["enabled"] and not entry["optional"]
    ] == ["speckit.crossrepo.impact"]
    assert not hooks.get("after_tasks")
    skills = central / ".claude/skills"
    assert "hooks.after_plan" in (skills / "speckit-plan/SKILL.md").read_text()
    impact = (skills / "speckit-crossrepo-impact/SKILL.md").read_text()
    assert (
        ".specify/scripts/bash/check-prerequisites.sh --json --require-spec" in impact
    )
    run(central, "python3", CHECK)
    prereqs = json.loads(
        run(
            central,
            ".specify/scripts/bash/check-prerequisites.sh",
            "--json",
            "--require-spec",
        )
    )
    assert Path(prereqs["FEATURE_DIR"]) == feature
    result = workflow(central, "multirepo-check", "impact", dispatch="external")
    members = {m["repo"]: m for m in result["members"]}
    assert set(members) == {"contract", "api", "edge", "web", "audit"}
    assert not result["waves"]
    assert all(
        not m["participant"] and m["status"] == "ready" for m in members.values()
    )
    assert members["edge"]["communicates_with"] == ["api"]
    assert members["web"]["communicates_with"] == ["edge"]
    assert members["api"]["constitution"] == str(central / "rules/services.md")
    assert members["contract"]["path"] == members["audit"]["path"]
    assert not (feature / "tasks.md").exists()
    assert not list((feature / "tasks").iterdir())
    assert not (tmp_path / "calls").exists()

    (central / "rules/services.md").unlink()
    blocked = workflow(central, "multirepo-check", "blocked", dispatch="external")
    assert {m["repo"] for m in blocked["members"] if m["status"] != "ready"} == {"api"}
    assert not (tmp_path / "calls").exists()


def test_workers_receive_plan_and_scoped_rules(tmp_path, monkeypatch):
    central, feature = contract_workspace(tmp_path)
    # Replay the plan from the agent trial. The CLI does not author plans.
    plan = (ROOT / "tests/golden/impact/plan.md").read_text()
    assert plan.startswith((feature / "plan.md").read_text())
    (feature / "plan.md").write_text(plan)
    monkeypatch.setenv(
        "SPECKIT_INTEGRATION_CLAUDE_EXECUTABLE", str(FIXTURES / "impact-worker.sh")
    )
    for member, command in CHECKS.items():
        (feature / f"tasks/{member}.md").write_text(
            f"- [ ] T001 Review the profile change for `repo: {member}` in the plan.\n\n"
            f"## Verification\n\n- Syntax: `{command}`\n"
        )
    result = workflow(central, "multirepo", "rules")
    assert result["verification"] == {member: "verified" for member in CHECKS}
    assert sorted(calls(tmp_path)) == sorted(CHECKS)
    assert (feature / "plan.md").read_text() == plan
