"""Transfer a feature through local remotes and race two independent pickups."""

import json
from concurrent.futures import ThreadPoolExecutor

from test_prepare import (
    FEATURE_BRANCH,
    branch_workspace,
    commit,
    git,
    prepare,
    snapshot,
)

from scripts.dev.workspace import FEATURE, run

SCRIPT = ".specify/extensions/crossrepo/scripts/python/handoff.py"


def transfer(central, action, *options, ok=True, session="sender"):
    result = run(
        central,
        "python3",
        "-B",
        SCRIPT,
        action,
        "--branch",
        FEATURE_BRANCH,
        "--session",
        session,
        *options,
        ok=ok,
    )
    return json.loads(result) if ok else result


def setup(root):
    paths, remotes = branch_workspace(root)
    central, lib, back = paths
    prepare(central, ok=True)
    for path in paths:
        git(path, "config", "user.name", "Same developer")
        git(path, "config", "user.email", "demo@example.org")
    (lib / "tracked").write_text("unpushed")
    commit(lib, "Work in progress")
    (lib / "tracked").write_text("staged")
    git(lib, "add", "tracked")
    (lib / "tracked").write_text("unstaged")
    (lib / "new file").write_bytes(b"\x00binary")
    (lib / "private").write_text("unrelated")
    (central / FEATURE / "tasks.md").write_text("- [ ] T001 Verify the backend.\n")
    (back / "tracked").unlink()
    note = root / "note"
    note.write_text("Run the backend check for T001.\n")
    args = (
        "--feature",
        FEATURE,
        "--note",
        note,
        "--include",
        "lib",
        "new file",
        "--include-central",
        f"{FEATURE}/tasks.md",
    )
    return paths, remotes, args


def clone(root, remotes):
    root.mkdir()
    for path, remote in remotes.items():
        dest = root / path.name
        git(root, "clone", "-q", "--origin", "team", str(remote), str(dest))
        git(dest, "branch", "-m", "stable" if path.name == "lib" else "main")
        git(dest, "config", "user.name", "Same developer")
        git(dest, "config", "user.email", "demo@example.org")
    return root / "central"


def send(central, args, session="sender"):
    value = transfer(central, "handoff", *args, session=session)["approval"]
    return transfer(central, "handoff", *args, "--approved", value, session=session)


def restore(central, session):
    preview = transfer(central, "pickup", session=session)
    return transfer(
        central, "pickup", "--approved", preview["approval"], session=session
    )


def local_state(path):
    branch, refs, *diffs = snapshot(path)
    return (
        branch,
        [
            line
            for line in refs.splitlines()
            if "refs/remotes/team/crossrepo/" not in line
        ],
        diffs,
    )


def test_handoff_restore_and_single_claim(tmp_path, monkeypatch):
    monkeypatch.delenv("SPECIFY_FEATURE_NO_PERSIST", raising=False)
    paths, remotes, args = setup(tmp_path)
    central, lib, _ = paths
    before = [local_state(path) for path in paths]
    sent = send(central, args)
    assert sent["state"] == "available"
    assert [local_state(path) for path in paths] == before
    for remote in remotes.values():
        assert not git(remote, "branch", "--list", FEATURE_BRANCH)
    assert "pickup" in transfer(central, "guard", ok=False)
    receivers = [clone(tmp_path / name, remotes) for name in ("a", "b")]
    for dest in receivers:
        pointer = dest / ".specify/feature.json"
        if dest == receivers[1]:
            pointer.write_text('{"feature_directory":"specs/previous"}')
        preview = transfer(dest, "pickup", session=dest.parent.name)
        if dest == receivers[1]:
            assert "previous" in pointer.read_text()
        else:
            assert not pointer.exists()
        restored = transfer(
            dest, "pickup", "--approved", preview["approval"], session=dest.parent.name
        )
        resolved = run(
            dest,
            "bash",
            ".specify/scripts/bash/check-prerequisites.sh",
            "--json",
            "--paths-only",
        )
        assert json.loads(resolved)["FEATURE_DIR"] == str(dest / FEATURE)
        assert not (dest.parent / "lib/.specify/feature.json").exists()
        assert "T001" in restored["note"]
        assert restored["feature"] == FEATURE
        member = dest.parent / "lib"
        assert git(member, "rev-parse", "HEAD") == git(lib, "rev-parse", "HEAD")
        assert git(member, "show", ":tracked") == "staged"
        assert (member / "tracked").read_text() == "unstaged"
        assert (member / "new file").read_bytes() == b"\x00binary"
        assert not (member / "private").exists()
        assert not (dest.parent / "back/tracked").exists()
        assert (dest / FEATURE / "tasks.md").read_bytes() == (
            central / FEATURE / "tasks.md"
        ).read_bytes()
        assert restore(dest, dest.parent.name)["handoff"] == sent["handoff"]

    def claim(dest):
        try:
            return transfer(
                dest, "claim", "--handoff", sent["handoff"], session=dest.parent.name
            )
        except RuntimeError as exc:
            assert "claim" in str(exc).lower()
            return None

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(claim, receivers))
    (winner,) = [result["session"] for result in results if result]
    assert transfer(central, "guard", session=winner)["state"] == "claimed"
    assert "claim" in transfer(central, "guard", ok=False)
    assert "claim" in transfer(central, "pickup", ok=False)
    second = send(tmp_path / winner / "central", args, session=winner)
    assert second["handoff"] != sent["handoff"]
    assert "pickup" in transfer(central, "guard", session=winner, ok=False)


def test_stale_preview_partial_transfer_and_remote_changes(tmp_path):
    paths, remotes, args = setup(tmp_path)
    central, lib, back = paths
    git(lib, "push", "-qu", "team", FEATURE_BRANCH)
    tip = git(remotes[lib], "rev-parse", FEATURE_BRANCH)
    original = transfer(central, "handoff", *args)["approval"]
    (lib / "new file").write_text("different")
    assert "Stale" in transfer(
        central, "handoff", *args, "--approved", original, ok=False
    )
    hook = remotes[back] / ".git/hooks/pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    preview = transfer(central, "handoff", *args)["approval"]
    assert "Partial transfer" in transfer(
        central, "handoff", *args, "--approved", preview, ok=False
    )
    assert not git(remotes[central], "branch", "--list", "crossrepo/handoff/*")
    assert git(remotes[lib], "branch", "--list", "crossrepo/snapshots/*")
    hook.unlink()
    sent = send(central, args)
    assert git(remotes[lib], "rev-parse", FEATURE_BRANCH) == tip
    dest = clone(tmp_path / "receiver", remotes)
    assert restore(dest, "office")["handoff"] == sent["handoff"]
    assert git(dest.parent / "lib", "rev-parse", "@{upstream}") == tip
    git(remotes[lib], "switch", FEATURE_BRANCH)
    (remotes[lib] / "tracked").write_text("unexpected")
    commit(remotes[lib], "Concurrent work")
    assert "remote branch changed" in transfer(
        dest, "claim", "--handoff", sent["handoff"], session="office", ok=False
    )
    assert "pickup" in transfer(dest, "guard", session="office", ok=False)


def test_dirty_receiver_and_missing_snapshot_block_all_switches(tmp_path):
    paths, remotes, args = setup(tmp_path)
    central, lib, back = paths
    sent = send(central, args)
    dest = clone(tmp_path / "receiver", remotes)
    before = snapshot(dest)
    unrelated = dest.parent / "back/local"
    unrelated.write_text("keep me")
    assert "Unrelated" in transfer(dest, "pickup", session="home", ok=False)
    assert snapshot(dest) == before and unrelated.read_text() == "keep me"
    unrelated.unlink()
    preview = transfer(dest, "pickup", session="home")["approval"]
    git(remotes[back], "branch", "-D", "crossrepo/snapshots/" + sent["handoff"])
    assert "Missing" in transfer(
        dest, "pickup", "--approved", preview, session="home", ok=False
    )
    assert snapshot(dest) == before


def test_interrupted_restore_and_original_checkout(tmp_path, monkeypatch):
    paths, remotes, args = setup(tmp_path)
    central, lib, back = paths
    sent = send(central, args)
    dest = clone(tmp_path / "receiver", remotes)
    hook = dest.parent / "lib/.git/hooks/post-checkout"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    preview = transfer(dest, "pickup", session="office")["approval"]
    transfer(dest, "pickup", "--approved", preview, session="office", ok=False)
    assert git(dest, "branch", "--show-current") == FEATURE_BRANCH
    assert git(dest.parent / "back", "branch", "--show-current") == "main"
    hook.unlink()
    assert restore(dest, "office")["restored"]
    monkeypatch.setenv("SPECIFY_FEATURE_NO_PERSIST", "1")
    assert restore(central, "home")["restored"]
    assert not (central / ".specify/feature.json").exists()
    assert (lib / "private").read_text() == "unrelated"
    assert (
        transfer(central, "claim", "--handoff", sent["handoff"], session="home")[
            "state"
        ]
        == "claimed"
    )
    assert "claim" in transfer(
        dest, "claim", "--handoff", sent["handoff"], session="office", ok=False
    )


def test_changed_destination_and_ignored_collision(tmp_path):
    paths, remotes, args = setup(tmp_path)
    central, lib, _ = paths
    value = transfer(central, "handoff", *args)["approval"]
    mirror = tmp_path / "different"
    git(tmp_path, "clone", "-q", "--bare", str(remotes[lib]), str(mirror))
    git(lib, "remote", "set-url", "team", str(mirror))
    assert "Stale" in transfer(central, "handoff", *args, "--approved", value, ok=False)
    assert not git(mirror, "branch", "--list", "crossrepo/*")
    git(lib, "remote", "set-url", "team", str(remotes[lib]))
    send(central, args)
    dest = clone(tmp_path / "receiver", remotes)
    target = dest.parent / "lib"
    with (target / ".git/info/exclude").open("a") as out:
        out.write("\nnew file\n")
    (target / "new file").write_text("local secret")
    assert "collision" in transfer(dest, "pickup", session="home", ok=False)
    assert (target / "new file").read_text() == "local secret"
