"""Compare the disposable package trial with the expected workflow results."""

import json
import sys
import tarfile
from pathlib import Path

from scripts.dev.workspace import ROOT, run

COMMAND = (sys.executable, "-m", "scripts.dev.sandbox")
GOLDEN = ROOT / "tests/golden/sandbox/local-package.json"


def test_list():
    assert "local-package" in run(ROOT, *COMMAND, "list")


def test_reject_unsafe_output(tmp_path):
    existing = tmp_path / "existing"
    existing.mkdir()
    marker = existing / "keep"
    marker.write_text("unchanged")
    assert "already exists" in run(
        ROOT, *COMMAND, "run", "local-package", "--out", existing, ok=False
    )
    assert list(existing.iterdir()) == [marker] and marker.read_text() == "unchanged"
    checkout = tmp_path / "checkout"
    checkout.symlink_to(ROOT, target_is_directory=True)
    assert "outside" in run(
        ROOT, *COMMAND, "run", "local-package", "--out", checkout / "sandbox", ok=False
    )


def test_local_package_iteration(tmp_path):
    out = tmp_path / "package trial"
    output = run(ROOT, *COMMAND, "run", "local-package", "--out", out)
    assert str(out / "evidence.json") in output
    evidence = json.loads((out / "evidence.json").read_text())
    assert evidence == json.loads(GOLDEN.read_text())
    run(out, "node", "--check", "profile.cjs")
    for name in ("central", "lib", "front", "back"):
        repo = out / name
        assert Path(run(repo, "git", "rev-parse", "--show-toplevel").strip()) == repo
        if name != "central":
            run(repo, "node", "check.cjs")
    builds = []
    for build in ("first", "second"):
        with tarfile.open(out / build / "demo-contract-0.0.1.tgz") as archive:
            builds.append(archive.extractfile("package/index.cjs").read())
    assert builds[0] != builds[1] == (out / "lib/index.cjs").read_bytes()
    for name in ("front", "back"):
        installed = out / name / "node_modules/@demo/contract/index.cjs"
        assert installed.read_bytes() == builds[1]
    feature = out / "central/specs/001-demo"
    assert (feature / "verification/report.md").is_file()
    assert "[ ] T004" in (feature / "tasks.md").read_text()
    for name in ("lib", "front", "back"):
        tasks = (feature / f"tasks/{name}.md").read_text()
        assert "T004" not in tasks and tasks.endswith(
            "## Verification\n\n- test: `node check.cjs`\n"
        )
