"""Check the installed release command with a local remote and a fake registry."""

import json

from test_prepare import commit, git, publish

from scripts.dev.workspace import FEATURE, run, workspace

SCRIPTS = ".specify/extensions/crossrepo/scripts/python"
MEMBERS = ("lib", "front", "back")


def release_workspace(root, *extra):
    central, feature = workspace(root, *MEMBERS, *extra)
    (feature / "plan.md").write_text("# Publish demo 1.2.0 for front and back\n")
    lines = []
    for i, member in enumerate(MEMBERS, start=1):
        task = f"- [X] T00{i} Update {member}.\n"
        lines.append(task)
        (feature / f"tasks/{member}.md").write_text(
            task + "\n## Verification\n\n- `true`\n"
        )
    (feature / "tasks.md").write_text("".join(lines))
    remote = publish(root / "lib")
    (remote / "tracked").write_text("release")
    commit(remote, "Release")
    revision = git(remote, "rev-parse", "HEAD")
    registry = root / "registry"
    registry.mkdir()
    (registry / "demo-1.1.0").write_text("previous")
    for name in MEMBERS[1:]:
        (root / name / "source").write_text("local")
        (root / name / "version").write_text("1.2.0")

    inputs = ("--feature", FEATURE, "--members", *MEMBERS)
    hooks = ("python3", "-B", f"{SCRIPTS}/convergence.py")
    review = json.loads(run(central, *hooks, "before", *inputs))["review"]
    after = json.loads(
        run(
            central,
            *hooks,
            "after",
            *inputs,
            "--review",
            review,
            "--outcome",
            "converged",
        )
    )
    assert after["converged"] and after["review"] != review
    check = (
        'test "$(cat source)" = registry && test "$(cat version)" = "$CROSSREPO_VERSION"'
        " && test ! -f override && test ! -f broken"
    )
    args = (
        *inputs,
        "--review",
        after["review"],
        "--producer",
        "lib",
        "--package",
        "demo",
        "--version",
        "1.2.0",
        "--registry-check",
        'test -f "../registry/$CROSSREPO_PACKAGE-$CROSSREPO_VERSION"',
        "--consumer",
        "front",
        check,
        "--consumer",
        "back",
        check,
    )
    tag = ("--tag", "v1.2.0", "--remote", "team", "--commit", revision)
    return central, remote, args, tag, review


def release(central, stage, *args, ok=True):
    result = run(central, "python3", "-B", f"{SCRIPTS}/release.py", stage, *args, ok=ok)
    return json.loads(result) if ok else result


def test_wait_for_registry_and_correct_remote_tag(tmp_path):
    central, remote, args, tag, _ = release_workspace(tmp_path)
    git(remote, "tag", "v1.2.0", "HEAD~")
    assert "different commit" in release(central, "available", *args, *tag, ok=False)
    git(remote, "tag", "-d", "v1.2.0")
    assert "Missing remote tag" in release(central, "available", *args, *tag, ok=False)
    git(
        remote,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.org",
        "tag",
        "-a",
        "v1.2.0",
        "-m",
        "Release",
    )
    assert "registry" in release(central, "available", *args, *tag, ok=False)
    for name in MEMBERS[1:]:
        assert (tmp_path / name / "source").read_text() == "local"
    (tmp_path / "registry/demo-1.2.0").write_text("released")
    available = release(central, "available", *args, *tag)
    assert available["version"] == "1.2.0" and not available["verified"]
    verify = (*args, *tag, "--release", available["release"])
    front, back = (tmp_path / name for name in MEMBERS[1:])
    (front / "source").write_text("registry")
    assert "back" in release(central, "verify", *verify, ok=False)
    (back / "source").write_text("registry")
    for marker in ("override", "broken"):
        (back / marker).touch()
        assert "back" in release(central, "verify", *verify, ok=False)
        (back / marker).unlink()
    (front / "version").write_text("1.1.0")
    assert "front" in release(central, "verify", *verify, ok=False)
    (front / "version").write_text("1.2.0")
    result = release(central, "verify", *verify)
    assert result["verified"] and result["consumers"] == ["front", "back"]
    git(remote, "tag", "-f", "v1.2.0", "HEAD~")
    assert "tag" in release(central, "verify", *verify, ok=False)
    assert not (tmp_path / "calls").exists()


def test_preserve_release_scope_and_convergence(tmp_path):
    central, _, args, _, before = release_workspace(tmp_path, "tools")
    (tmp_path / "registry/demo-1.2.0").touch()
    premature = list(args)
    premature[premature.index("--review") + 1] = before
    assert "convergence" in release(central, "available", *premature, ok=False)
    original = args
    args += ("--consumer", "tools", "test -f lock", "--central-check", "test -f lock")
    available = release(central, "available", *args)
    proof = ("--release", available["release"])
    assert "changed" in release(central, "verify", *original, *proof, ok=False)
    for name in MEMBERS[1:]:
        (tmp_path / name / "source").write_text("registry")
    assert "tools" in release(central, "verify", *args, *proof, ok=False)
    (tmp_path / "tools/lock").touch()
    assert "central" in release(central, "verify", *args, *proof, ok=False)
    (central / "lock").touch()
    assert release(central, "verify", *args, *proof)["verified"]
    (tmp_path / "registry/demo-1.2.0").unlink()
    assert "registry" in release(central, "verify", *args, *proof, ok=False)
    (central / FEATURE / "plan.md").write_text("# Different release\n")
    assert "convergence" in release(central, "available", *args, ok=False)
    assert (central / ".claude/skills/speckit-crossrepo-release/SKILL.md").is_file()
