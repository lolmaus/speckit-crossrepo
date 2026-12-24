"""Replay the R02 experiment. Only the test knows the task format and package manager."""

import json
import re

import yaml

from conftest import FIXTURES, calls, run, workflow, workspace


def prepare_packages(root):
    for name in ("lib", "front", "back"):
        if name == "lib":
            package = {
                "name": "@demo/contract",
                "version": "0.0.1",
                "main": "index.cjs",
                "files": ["index.cjs"],
            }
            checks = "assert.equal(require('./index.cjs').label(' Ana '), 'Ana');"
        else:
            package = {"name": name, "private": True}
            expected = "s" if name == "front" else "({label:s})"
            checks = f"""const {{present}} = require('./app.cjs');
const expected = s => {expected};
assert.deepEqual(present(' Ana '), expected('Ana'));
assert.deepEqual(present('  '), expected('Guest'));"""
        (root / name / "package.json").write_text(json.dumps(package))
        (root / name / "check.cjs").write_text(
            "const assert = require('node:assert/strict');\n" + checks + "\n"
        )


def pack(root, build):
    out = root / build
    out.mkdir()
    run(root / "lib", "pnpm", "pack", "--pack-destination", out)
    return next(out.glob("*.tgz"))


def refresh(root, package, *clients):
    for name in clients:
        run(
            root / name,
            "pnpm",
            "add",
            "--store-dir",
            root / "store",
            "--offline",
            "--ignore-scripts",
            package,
        )
    return [
        name
        for name in ("front", "back")
        if (root / name / "node_modules/@demo/contract/index.cjs").read_bytes()
        != (root / "lib/index.cjs").read_bytes()
    ]


def select_members(central):
    # Expose upstream step inputs only in the trial, without editing the installed workflow.
    path = central / ".specify/workflows/multirepo/workflow.yml"
    flow = yaml.safe_load(path.read_text())
    flow["workflow"]["id"] = "trial"
    flow["inputs"]["members"] = {
        "type": "string",
        "required": True,
        "prompt": "Select members.",
    }
    step = next(s for s in flow["steps"] if s["type"] == "multirepo-implement")
    step.update(repos="{{ inputs.members }}", max_concurrency=2)
    trial = central.parent / "trial"
    trial.mkdir()
    (trial / "workflow.yml").write_text(yaml.safe_dump(flow, sort_keys=False))
    run(central, "specify", "workflow", "add", trial, "--dev")


def test_local_package_iteration(tmp_path, monkeypatch):
    central, feature = workspace(tmp_path, "lib", "front", "back")
    prepare_packages(tmp_path)
    select_members(central)
    monkeypatch.setenv(
        "SPECKIT_INTEGRATION_CLAUDE_EXECUTABLE", str(FIXTURES / "package-worker.sh")
    )
    root = feature / "tasks.md"
    root.write_text("""# Display names

## Names

- [ ] T001 [lib] Trim the name.
- [ ] T002 [front] Display the label.
- [ ] T003 [back] Return the label.

## Counts

- [ ] T004 [lib] Add a count.
""")
    checks = "## Verification\n\n- test: `node check.cjs`\n"
    current = re.compile(r"^- \[ \] (T\d+) \[(\w+)\] (.+)$", re.MULTILINE)

    def assign(*members):
        for task, member, desc in current.findall(
            root.read_text().split("## Counts")[0]
        ):
            if member in members:
                path = feature / f"tasks/{member}.md"
                text = path.read_text() if path.exists() else checks
                if task not in text:
                    path.write_text(
                        text.replace(checks, f"- [ ] {task} {desc}\n\n" + checks)
                    )

    def reconcile(result, *expected):
        if result["verification"] != dict.fromkeys(expected, "verified"):
            return
        text = root.read_text()
        for member in expected:
            for task in re.findall(
                r"^- \[X\] (T\d+) ",
                (feature / f"tasks/{member}.md").read_text(),
                re.MULTILINE,
            ):
                text = text.replace(f"[ ] {task} [{member}]", f"[X] {task} [{member}]")
        root.write_text(text)

    assign("lib")
    preview = workflow(
        central, "trial", "preview", members="lib", dispatch="external", phase="bundles"
    )
    assert preview["waves"] == [["lib"]]
    assert preview["results"][0]["governance"] == str(feature / "governance/lib.md")
    assert not (tmp_path / "calls").exists()
    reconcile(workflow(central, "trial", "library", members="lib"), "lib")
    assert "[X] T001" in root.read_text()
    assert not refresh(tmp_path, pack(tmp_path, "first"), "front", "back")
    assign("front", "back")
    failed = workflow(central, "trial", "consumers", members="front,back", ok=False)
    assert failed["waves"] == [["back", "front"]]
    assert failed["verification"] == {"front": "failed", "back": "failed"}
    assert calls(tmp_path)[0] == "lib" and sorted(calls(tmp_path)[1:]) == [
        "back",
        "front",
    ]
    assert all(
        "[X]" in (feature / f"tasks/{m}.md").read_text() for m in ("front", "back")
    )
    reconcile(failed, "front", "back")
    assert "[ ] T002" in root.read_text() and "[ ] T003" in root.read_text()

    correction = "- [ ] T005 [lib] Return Guest for an empty name.\n\n"
    root.write_text(root.read_text().replace("## Counts", correction + "## Counts"))
    assign("lib")
    reconcile(workflow(central, "trial", "repair", members="lib"), "lib")
    assert "[X] T005" in root.read_text()
    fixed = pack(tmp_path, "second")
    assert refresh(tmp_path, fixed, "front") == ["back"]
    stale = workflow(central, "multirepo", "stale", dispatch="external", ok=False)
    assert stale["verification"] == {
        "lib": "verified",
        "front": "verified",
        "back": "failed",
    }
    assert not refresh(tmp_path, fixed, "back")
    precheck = workflow(
        central,
        "trial",
        "precheck",
        members="front,back",
        dispatch="external",
        phase="precheck",
        through_wave="0",
    )
    assert precheck["verification"] == {"front": "verified", "back": "verified"}
    assert {r["status"] for r in precheck["results"]} == {"skipped"}
    final = workflow(central, "multirepo", "complete")
    reconcile(final, "lib", "front", "back")
    assert calls(tmp_path)[3:] == ["lib"]
    assert root.read_text().count("[X]") == 4 and "[ ] T004" in root.read_text()
    assert all(
        "T004" not in p.read_text() and p.read_text().endswith(checks)
        for p in (feature / "tasks").glob("*.md")
    )
