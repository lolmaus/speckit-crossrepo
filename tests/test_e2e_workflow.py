"""Reproduce the upstream happy sandbox through the companion installation."""

from scripts.dev.workspace import calls, workflow, workspace


def test_happy(tmp_path):
    central, feature = workspace(tmp_path, "s3", "lambda")
    page = feature / "tasks.md"
    page.write_text(
        "# Orchestration\n\n| Member | Tasks | Status |\n|---|---|---|\n"
        "| s3 | tasks/s3.md | pending |\n| lambda | tasks/lambda.md | pending |\n"
    )
    for name, task in (("s3", "Create the bucket."), ("lambda", "Write the handler.")):
        (feature / f"tasks/{name}.md").write_text(
            f"- [ ] T001 {task}\n\n## Verification\n\n- check: `true`\n"
        )
    assert workflow(central, "multirepo-check", "check")["waves"] == [
        ["s3"],
        ["lambda"],
    ]
    assert not (tmp_path / "calls").exists()
    result = workflow(central, "multirepo", "happy")
    assert calls(tmp_path) == ["s3", "lambda"]
    assert result["verification"] == {"s3": "verified", "lambda": "verified"}
    assert page.read_text().count("| verified |") == 2
    assert (feature / "verification/report.md").is_file()
    log = (tmp_path / "calls").read_text()
    for name in ("s3", "lambda"):
        bundle = feature / f"governance/{name}.md"
        assert bundle.is_file()
        assert f"tasks/{name}.md {bundle}" in log
    assert log.count("no_persist=1") == 2
