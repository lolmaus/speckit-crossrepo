"""Exercise the installed review command against disposable Git remotes."""

import json

from test_prepare import (
    FEATURE_BRANCH,
    branch_workspace,
    commit,
    git,
    prepare,
    snapshot,
)

from scripts.dev.workspace import run

SCRIPT = ".specify/extensions/crossrepo/scripts/python/review.py"


def review(central, action, *options, ok=True, branch=FEATURE_BRANCH):
    result = run(
        central, "python3", "-B", SCRIPT, action, "--feature", branch, *options, ok=ok
    )
    return json.loads(result) if ok else result


def setup_feature(tmp_path):
    paths, remotes = branch_workspace(tmp_path)
    central, lib, _ = paths
    prepare(central, ok=True)
    git(lib, "config", "user.name", "Test")
    git(lib, "config", "user.email", "test@example.org")
    (lib / "tracked").write_text("staged change")
    git(lib, "add", "tracked")
    message = tmp_path / "commit message"
    message.write_text("feat: handle blank names\n\nUse the fallback for whitespace.\n")
    return central, lib, remotes[lib], message


def test_remote_advances_after_commit_approval(tmp_path):
    central, lib, remote, message = setup_feature(tmp_path)
    git(lib, "push", "-qu", "team", FEATURE_BRANCH)
    options = ("--member", "lib", "--message-file", message)
    preview = review(central, "commit", *options)
    before = snapshot(lib)
    git(remote, "switch", FEATURE_BRANCH)
    (remote / "other").write_text("another developer")
    commit(remote, "Concurrent work")
    blocked = review(
        central, "commit", *options, "--approved", preview["approval"], ok=False
    )
    assert "remote-ahead" in blocked
    assert snapshot(lib) == before
    assert "remote-ahead" in review(central, "status", ok=False)
    assert not (tmp_path / "calls").exists()


def test_target_advances_after_push_approval(tmp_path):
    central, lib, remote, _ = setup_feature(tmp_path)
    commit(lib, "Local")
    args = ("push", "--member", "lib")
    preview = review(central, *args)
    before = snapshot(lib)
    (remote / "other").write_text("new base change")
    commit(remote, "Advance target")
    result = review(central, *args, "--approved", preview["approval"], ok=False)
    assert "stale" in result
    assert snapshot(lib) == before
    assert not git(remote, "branch", "--list", FEATURE_BRANCH)
    updated = review(central, *args)
    assert updated["base_revision"] == git(remote, "rev-parse", "HEAD")
    assert updated["approval"] != preview["approval"]


def test_separate_commit_and_push_with_unrelated_work(tmp_path):
    central, lib, remote, message = setup_feature(tmp_path)
    (lib / "tracked").write_text("additional unstaged work")
    (lib / "other").write_text("new unrelated work")
    rows = review(central, "status")["repositories"]
    assert len(rows) == 3
    assert rows[1]["members"] == ["lib", "verify"]
    assert rows[1]["push_status"] == "unpublished"
    assert rows[1]["target"] == "base/dev"
    options = ("--member", "lib", "--message-file", message)
    before = snapshot(lib)
    proposal = review(central, "commit", *options)
    assert snapshot(lib) == before
    apply = ("--approved", proposal["approval"])
    original = message.read_text()
    message.write_text("different")
    assert "stale" in review(central, "commit", *options, *apply, ok=False)
    message.write_text(original)
    result = review(central, "commit", *options, *apply)
    head = git(lib, "rev-parse", "HEAD")
    assert result["revision"] == head
    assert git(lib, "log", "-1", "--format=%B") == original.strip()
    assert git(lib, "show", "HEAD:tracked") == "staged change"
    assert (lib / "tracked").read_text() == "additional unstaged work"
    assert git(lib, "status", "--porcelain").endswith("?? other")
    assert not git(remote, "branch", "--list", FEATURE_BRANCH)
    assert "stale" in review(central, "push", "--member", "lib", *apply, ok=False)
    push = review(central, "push", "--member", "lib")
    assert push["commits"] == [head]
    assert not git(remote, "branch", "--list", FEATURE_BRANCH)
    result = review(central, "push", "--member", "lib", "--approved", push["approval"])
    assert result["push_status"] == "pushed"
    assert result["commits"] == [head] and not result["outgoing"]
    assert (
        git(remote, "rev-parse", FEATURE_BRANCH)
        == head
        == git(lib, "rev-parse", "@{u}")
    )
    assert review(central, "status")["repositories"][1]["remote_revision"] == head
    assert "nothing-to-push" in review(central, "push", "--member", "lib", ok=False)


def test_recheck_push_destination_and_divergence(tmp_path):
    central, lib, remote, _ = setup_feature(tmp_path)
    git(lib, "push", "-qu", "team", FEATURE_BRANCH)
    commit(lib, "Local")
    args = ("push", "--member", "lib")
    push = review(central, *args)
    assert push["push_status"] == "unpushed"
    assert push["outgoing"] == [git(lib, "rev-parse", "HEAD")]
    git(lib, "remote", "set-url", "--push", "team", str(tmp_path / "elsewhere"))
    assert "ambiguous-push-destination" in review(
        central, *args, "--approved", push["approval"], ok=False
    )
    git(lib, "config", "--unset", "remote.team.pushurl")
    git(remote, "switch", FEATURE_BRANCH)
    (remote / "tracked").write_text("another change")
    commit(remote, "Remote")
    before = [snapshot(path) for path in (remote, lib)]
    assert "diverged" in review(
        central, *args, "--approved", push["approval"], ok=False
    )
    assert [snapshot(path) for path in (remote, lib)] == before


def test_central_commit_and_unavailable_remote(tmp_path):
    central, lib, remote, message = setup_feature(tmp_path)
    skill = central / ".claude/skills/speckit-crossrepo-review/SKILL.md"
    assert skill.is_file()
    git(central, "config", "user.name", "Test")
    git(central, "config", "user.email", "test@example.org")
    args = ("commit", "--central", "--message-file", message)
    assert "nothing-staged" in review(central, *args, ok=False)
    (central / "tracked").write_text("update the central plan")
    git(central, "add", "tracked")
    before = snapshot(lib)
    preview = review(central, *args)
    review(central, *args, "--approved", preview["approval"])
    assert snapshot(lib) == before
    remote.rename(tmp_path / "offline")
    assert "remote-unavailable" in review(
        central, "commit", "--member", "lib", "--message-file", message, ok=False
    )
    assert snapshot(lib) == before


def test_wrong_branch_changed_index_and_hook_retry(tmp_path):
    central, lib, remote, message = setup_feature(tmp_path)
    options = ("--member", "lib", "--message-file", message)
    proposal = review(central, "commit", *options)
    apply = ("--approved", proposal["approval"])
    git(lib, "switch", "stable")
    assert "wrong-branch" in review(central, "commit", *options, *apply, ok=False)
    assert "base-branch" in review(
        central, "commit", *options, branch="stable", ok=False
    )
    git(lib, "switch", FEATURE_BRANCH)
    (lib / "tracked").write_text("different staged change")
    git(lib, "add", "tracked")
    assert "stale" in review(central, "commit", *options, *apply, ok=False)
    (lib / "tracked").write_text("staged change")
    git(lib, "add", "tracked")
    hook = lib / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\ntest -f .git/ready\n")
    hook.chmod(0o755)
    before = snapshot(lib)
    assert "commit-failed" in review(central, "commit", *options, *apply, ok=False)
    assert snapshot(lib) == before
    (lib / ".git/ready").touch()
    review(central, "commit", *options, *apply)
    push = review(central, "push", "--member", "lib")
    git(remote, "branch", FEATURE_BRANCH)
    assert "collision" in review(
        central, "push", "--member", "lib", "--approved", push["approval"], ok=False
    )
