"""Exercise a scoped assignment and recovery through installed upstream workers."""

import json

import yaml

from scripts.dev.sandbox import pack, prepare_packages, refresh
from scripts.dev.workspace import FEATURE, FIXTURES, calls, run, workspace

SCRIPT = ".specify/extensions/crossrepo/scripts/python/iterate.py"
CHECKS = "## Verification\n\n- test: `node check.cjs`\n"


def invoke(central, action, selection, *, ok=True, approval=None):
    args = [action, "--feature", FEATURE]
    for name, ids in selection.items():
        args.extend(["--repo", name, *ids] if ids else ["--check", name])
    if approval:
        args.extend(["--approved", approval])
    output = run(central, "python3", SCRIPT, *args, ok=ok)
    return json.loads(output) if ok else output


def test_reject_unsafe_assignment_and_incomplete_verification(tmp_path):
    central, feature = workspace(tmp_path, "lib", "web")
    root = feature / "tasks.md"
    root.write_text("""# A change

## Phase 3: First story

```text
- [ ] T001 Example
```
- [ ] T001 [US1] Change the library.
- [ ] T002 [US1] Use the new field.

## Phase 4: Later
- [ ] T003 [US2] Write docs.
""")
    initial = root.read_bytes()
    selection = {"lib": ["T001"], "web": ["T002"]}
    lib = feature / "tasks/lib.md"
    web = feature / "tasks/web.md"
    checks = "## Verification\n\n- test: `true`\n"
    lib.write_text(checks)
    web.write_text(checks)
    assert "approval" in invoke(central, "start", selection, ok=False)
    assert "Unknown" in invoke(central, "preview", {"lib": ["T099"]}, ok=False)
    assert "Duplicate" in invoke(
        central, "preview", {"lib": ["T001", "T001"]}, ok=False
    )
    web.write_text("---\nready: false\n---\n" + checks)
    assert "hold" in invoke(central, "preview", selection, ok=False)
    web.write_text("## Verification\n")
    assert "Verification" in invoke(central, "preview", selection, ok=False)
    web.write_text(checks)
    assert lib.read_text() == checks
    preview = invoke(central, "preview", selection)
    assert preview["wave"] == ["lib"]
    assert preview["waves"] == [["lib"], ["web"]]
    assert (
        preview["selection"]["web"]["tasks"][0]["text"]
        == "T002 [US1] Use the new field."
    )
    assert preview["selection"]["lib"]["checks"][0]["command"] == "true"
    approval = preview["approval"]
    lib.write_text(checks.replace("true", "touch should-not-run"))
    assert "stale approval" in invoke(
        central, "start", selection, ok=False, approval=approval
    )
    assert not (tmp_path / "lib/should-not-run").exists()
    lib.write_text(checks)
    assert lib.read_text() == checks
    result = invoke(central, "start", selection, approval=approval)
    assert result["workers"][0]["repo"] == "lib"
    assert "T002" not in web.read_text()
    assert "T003" not in lib.read_text()
    assert "incomplete" in invoke(
        central, "verify", selection, ok=False, approval=approval
    )
    lib.write_text(lib.read_text().replace("Change the library", "Something else"))
    assert "T001" in invoke(central, "preview", selection, ok=False)
    lib.write_text("- [ ] T003 [US2] Write docs.\n\n" + checks)
    assert "T003" in invoke(central, "preview", selection, ok=False)
    assert root.read_bytes() == initial
    assert not (tmp_path / "calls").exists()


def test_correct_library_and_resume_consumers(tmp_path, monkeypatch):
    central, feature = workspace(tmp_path, "lib", "front", "back")
    prepare_packages(tmp_path)
    monkeypatch.setenv(
        "SPECKIT_INTEGRATION_CLAUDE_EXECUTABLE", str(FIXTURES / "package-worker.sh")
    )
    root = feature / "tasks.md"
    initial = (FIXTURES / "display-names.md").read_text()
    root.write_text(initial)
    selection = {"lib": ["T001"], "front": ["T002"], "back": ["T003"]}
    for name in selection:
        (feature / f"tasks/{name}.md").write_text(CHECKS)
    manifest = central / ".specify/workspace.yml"
    data = yaml.safe_load(manifest.read_text())
    for member in data["members"][1:]:
        member["depends_on"] = ["installed"]
    data["members"].append({"id": "installed", "path": "../lib", "depends_on": ["lib"]})
    manifest.write_text(yaml.safe_dump(data))
    (feature / "tasks/installed.md").write_text(
        "## Verification\n\n"
        "- frontend: `cmp index.cjs ../front/node_modules/@demo/contract/index.cjs`\n"
        "- backend: `cmp index.cjs ../back/node_modules/@demo/contract/index.cjs`\n"
    )
    assert "--check installed" in invoke(central, "preview", selection, ok=False)
    selection["installed"] = []
    approval = invoke(central, "preview", selection)["approval"]
    result = invoke(central, "cli", selection, approval=approval)
    assert result["closed"] == ["T001"]
    assert calls(tmp_path) == ["lib"]
    assert (feature / "tasks/front.md").read_text() == CHECKS
    assert "installed" in invoke(
        central, "start", selection, ok=False, approval=approval
    )
    assert (feature / "tasks/front.md").read_text() == CHECKS
    assert invoke(central, "preview", selection)["before_dispatch"] == ["installed"]
    assert refresh(tmp_path, pack(tmp_path, "first"), "front", "back") == []
    assert "failed" in invoke(central, "cli", selection, ok=False, approval=approval)
    assert sorted(calls(tmp_path)[1:]) == ["back", "front"]
    assert root.read_text() == initial.replace("[ ] T001", "[X] T001")
    correction = (
        "- [ ] T005 [US1] Return Guest after trimming a blank name in lib/index.cjs."
    )
    root.write_text(
        root.read_text().replace("## Phase 4", correction + "\n\n## Phase 4")
    )
    selection["lib"].append("T005")
    assert "stale approval" in invoke(
        central, "cli", selection, ok=False, approval=approval
    )
    approval = invoke(central, "preview", selection)["approval"]
    assert invoke(central, "cli", selection, approval=approval)["closed"] == ["T005"]
    fixed = pack(tmp_path, "second")
    assert refresh(tmp_path, fixed, "front") == ["back"]
    for action in ("start", "cli"):
        error = invoke(central, action, selection, ok=False, approval=approval)
        assert "'installed': 'failed'" in error
        assert calls(tmp_path)[3:] == ["lib"]
    assert "backend" in (feature / "verification/installed.log").read_text()
    assert "failed" in invoke(central, "verify", selection, ok=False, approval=approval)
    assert "[ ] T002" in root.read_text() and "[ ] T003" in root.read_text()
    assert refresh(tmp_path, fixed, "back") == []
    assert not invoke(central, "start", selection, approval=approval)["workers"]
    result = invoke(central, "verify", selection, approval=approval)
    assert result["complete"] and sorted(result["closed"]) == ["T002", "T003"]
    assert set(result["verification"]) == set(selection)
    assert root.read_text().count("[X]") == 4 and "[ ] T004" in root.read_text()
    for name in ("lib", "front", "back"):
        text = (feature / f"tasks/{name}.md").read_text()
        assert "T004" not in text and text.endswith(CHECKS)
        assert text.count("## Phase 3") == 1
    assert "[X] T002 [P] [US1]" in (feature / "tasks/front.md").read_text()
    assert (feature / "tasks/lib.md").read_text().count("T001") == 1
    assert invoke(central, "cli", selection, approval=approval)["complete"]
    assert calls(tmp_path)[3:] == ["lib"]


def test_verification_member_and_interrupted_assignment(tmp_path):
    central, feature = workspace(tmp_path, "service")
    manifest = central / ".specify/workspace.yml"
    data = yaml.safe_load(manifest.read_text())
    data["members"][0]["tasks_file"] = "tasks/custom.md"
    data["members"].append({"id": "audit", "path": "../service"})
    manifest.write_text(yaml.safe_dump(data))
    root = feature / "tasks.md"
    root.write_text("- [ ] T001 Check service.\n- [ ] T002 Later.\n")
    custom = feature / "tasks/custom.md"
    custom.write_text("## Verification\n\n- `true`\n")
    audit = feature / "tasks/audit.md"
    audit.write_text("## Verification\n\n- `test -f passed`\n")
    assert "same checkout" in invoke(
        central, "preview", {"service": ["T001"], "audit": ["T002"]}, ok=False
    )
    data["members"][1]["depends_on"] = ["service"]
    manifest.write_text(yaml.safe_dump(data))
    selection = {"service": ["T001"], "audit": []}
    approval = invoke(central, "preview", selection)["approval"]
    for _ in range(2):
        result = invoke(central, "start", selection, approval=approval)
        assert [w["tasks_file"] for w in result["workers"]] == ["tasks/custom.md"]
    assert custom.read_text().count("T001") == 1
    custom.write_text(custom.read_text().replace("[ ]", "[X]"))
    assert "failed" in invoke(central, "verify", selection, approval=approval, ok=False)
    assert "[ ] T001" in root.read_text()
    (tmp_path / "service/passed").touch()
    assert invoke(central, "verify", selection, approval=approval)["complete"]
    assert root.read_text() == "- [X] T001 Check service.\n- [ ] T002 Later.\n"
    assert not (tmp_path / "calls").exists()


def test_refresh_covers_an_importer_without_worker_tasks(tmp_path):
    central, feature = workspace(tmp_path, "lib", "front", "back")
    manifest = central / ".specify/workspace.yml"
    data = yaml.safe_load(manifest.read_text())
    data["members"][1]["depends_on"] = ["installed"]
    data["members"].extend(
        [
            {"id": "installed", "path": "../lib", "depends_on": ["lib"]},
            {"id": "integration", "path": "../front", "depends_on": ["front", "back"]},
        ]
    )
    manifest.write_text(yaml.safe_dump(data))
    root = feature / "tasks.md"
    root.write_text(
        "- [ ] T001 Render the new field.\n- [ ] T002 Check the page manually.\n"
    )
    for member in ("lib", "front", "back"):
        (tmp_path / member / "field").write_text("current")
    (feature / "tasks/installed.md").write_text(
        "## Verification\n\n- `cmp field ../front/field`\n- `cmp field ../back/field`\n"
    )
    (feature / "tasks/front.md").write_text("## Verification\n\n- `test -s field`\n")
    (feature / "tasks/integration.md").write_text(
        "## Verification\n\n- `test -f ready`\n"
    )
    selection = {"front": ["T001"], "installed": [], "integration": []}
    preview = invoke(central, "preview", selection)
    assert preview["before_dispatch"] == ["installed"]
    approval = preview["approval"]
    (tmp_path / "back/field").write_text("stale")
    assert "installed" in invoke(central, "cli", selection, ok=False, approval=approval)
    assert not (tmp_path / "calls").exists()
    (tmp_path / "back/field").write_text("current")
    assert "integration" in invoke(
        central, "cli", selection, ok=False, approval=approval
    )
    assert "[ ] T001" in root.read_text()
    (tmp_path / "front/ready").touch()
    result = invoke(central, "verify", selection, approval=approval)
    assert result["closed"] == ["T001"]
    assert calls(tmp_path) == ["front"]
    assert "[ ] T002" in root.read_text()
