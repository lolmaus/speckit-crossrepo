"""Run the local package trial in a new disposable workspace."""

# Adapted from Joao Victor's speckit-multirepo sandbox. See LICENSE.multirepo.
import argparse
import json
import os
import re
import tempfile
from pathlib import Path

import yaml

from scripts.dev.workspace import ROOT, calls, run, sandbox_env, workflow, workspace


def prepare_packages(root):
    for name in ("lib", "front", "back"):
        if name == "lib":
            package: dict[str, object] = {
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


def local_package(out: Path):
    """Run the prepared two-build scenario in the sandbox process."""
    os.environ.update(sandbox_env(out, "package-worker.sh"))
    os.environ.pop("SPECIFY_FEATURE_DIRECTORY", None)
    central, feature = workspace(out, "lib", "front", "back")
    prepare_packages(out)
    select_members(central)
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
    bundle = feature / "governance/lib.md"
    if (
        (out / "calls").exists()
        or not bundle.is_file()
        or preview["results"][0]["governance"] != str(bundle)
    ):
        raise RuntimeError("The preview must prepare library rules without dispatch.")
    library = workflow(central, "trial", "library", members="lib")
    reconcile(library, "lib")
    initial = refresh(out, pack(out, "first"), "front", "back")
    if initial:
        raise RuntimeError(f"Initial install failed for {initial}")

    assign("front", "back")
    failed = workflow(central, "trial", "consumers", members="front,back", ok=False)
    reconcile(failed, "front", "back")
    pending = [task for task, _, _ in current.findall(root.read_text())]
    checked = [
        name
        for name in ("front", "back")
        if "[X]" in (feature / f"tasks/{name}.md").read_text()
    ]

    correction = "- [ ] T005 [lib] Return Guest for an empty name.\n\n"
    root.write_text(root.read_text().replace("## Counts", correction + "## Counts"))
    assign("lib")
    repair = workflow(central, "trial", "repair", members="lib")
    reconcile(repair, "lib")
    fixed = pack(out, "second")
    stale_clients = refresh(out, fixed, "front")
    if stale_clients != ["back"]:
        raise RuntimeError(
            f"Expected only the backend to be stale, got {stale_clients}"
        )
    stale = workflow(central, "multirepo", "stale", dispatch="external", ok=False)
    remaining = refresh(out, fixed, "back")
    if remaining:
        raise RuntimeError(f"Stale local packages after refresh: {remaining}")
    precheck = workflow(
        central,
        "trial",
        "precheck",
        members="front,back",
        dispatch="external",
        phase="precheck",
        through_wave="0",
    )
    final = workflow(central, "multirepo", "complete")
    reconcile(final, "lib", "front", "back")
    if final["verification"] != dict.fromkeys(("lib", "front", "back"), "verified"):
        raise RuntimeError("Expected verification for all three members.")
    dispatches = calls(out)
    # The two independent workers can start in either order.
    return {
        "scenario": "local-package",
        "preview": preview["waves"],
        "library": library["verification"],
        "consumers": {
            "waves": failed["waves"],
            "verification": failed["verification"],
            "checked_by_workers": checked,
            "open_central_tasks": pending,
        },
        "repair": repair["verification"],
        "partial_refresh": {
            "stale": stale_clients,
            "verification": stale["verification"],
        },
        "precheck": {
            "verification": precheck["verification"],
            "workers": {r["repo"]: r["status"] for r in precheck["results"]},
        },
        "complete": final["verification"],
        "agent_calls": [*dispatches[:1], *sorted(dispatches[1:3]), *dispatches[3:]],
        "completed_tasks": re.findall(
            r"^- \[X\] (T\d+)", root.read_text(), re.MULTILINE
        ),
        "open_tasks": [task for task, _, _ in current.findall(root.read_text())],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list", help="List sandbox scenarios.")
    trial = commands.add_parser("run", help="Run a scenario and save evidence.json.")
    trial.add_argument("scenario", choices=["local-package"])
    trial.add_argument(
        "--out", type=Path, help="New directory outside the Crossrepo checkout."
    )
    args = parser.parse_args()
    if args.action == "list":
        print("local-package    Correct a library and refresh both local consumers.")
        return

    out = args.out or Path(tempfile.mkdtemp(prefix="crossrepo-sandbox-")) / "run"
    out = out.resolve()
    if out.is_relative_to(ROOT):
        parser.error("Choose an output path outside the Crossrepo checkout.")
    try:
        out.mkdir(parents=True)
    except FileExistsError:
        parser.error(f"Output directory already exists: {out}")
    print(f"Workspace  {out}", flush=True)
    evidence = local_package(out)
    path = out / "evidence.json"
    path.write_text(json.dumps(evidence, indent=2) + "\n")
    print(f"{'Consumer checks':<28}{'Frontend':<12}Backend")
    for label, checks in (
        ("Original package", evidence["consumers"]["verification"]),
        ("Frontend updated", evidence["partial_refresh"]["verification"]),
        ("Both updated", evidence["complete"]),
    ):
        print(f"{label:<28}{checks['front']:<12}{checks['back']}")
    print(f"Evidence   {path}")


if __name__ == "__main__":
    main()
