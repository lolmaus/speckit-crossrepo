"""Run the installed Git check against local remotes with independent histories."""

import json
from pathlib import Path

import yaml

from scripts.dev.workspace import init, install, run, workspace

PREPARE = ".specify/extensions/crossrepo/scripts/python/prepare.py"


def git(path, *args):
    return run(path, "git", *args).strip()


def commit(path, message):
    git(path, "add", "--force", ".")
    git(
        path,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.org",
        "commit",
        "-qm",
        message,
    )


def publish(path):
    remote = path.with_name(path.name + " remote")
    git(path, "init", "-q", "-b", "unused", str(remote))
    (path / "tracked").write_text("initial")
    commit(path, "Initial")
    git(path, "remote", "add", "team", str(remote))
    git(path, "push", "-qu", "team", "main:refs/heads/base/dev")
    git(remote, "switch", "-q", "base/dev")
    return remote


def inspect(central, *, ok):
    report = json.loads(run(central, "python3", PREPARE, ok=ok))
    assert report["can_prepare"] is ok
    rows = report["repositories"]
    by_root = {Path(row["path"]).name: row for row in rows}
    assert len(by_root) == len(rows)
    return by_root


def snapshot(path):
    return (
        git(path, "symbolic-ref", "HEAD"),
        git(path, "show-ref"),
        git(path, "status", "--porcelain"),
        git(path, "diff", "HEAD"),
        git(path, "diff", "--cached"),
    )


def test_workspace_reports_all_local_work_and_live_remote_changes(tmp_path):
    central, _ = workspace(tmp_path, "lib", "front", "back")
    lib, front, back = (tmp_path / name for name in ("lib", "front", "back"))
    config = central / ".specify/workspace.yml"
    manifest = yaml.safe_load(config.read_text())
    manifest["members"].extend(
        [
            {"id": "verify", "path": "../lib"},
            {"id": "nested", "path": "../front/src"},
        ]
    )
    config.write_text(yaml.safe_dump(manifest))
    (front / "src").mkdir()
    (front / "src/code").write_text("demo")
    paths = (central, lib, front, back)
    remotes = {path: publish(path) for path in paths}

    clean = inspect(central, ok=True)
    assert set(clean) == {"central", "lib", "front", "back"}
    assert clean["lib"]["members"] == ["lib", "verify"]
    assert clean["front"]["members"] == ["front", "nested"]
    assert all(not row["issues"] for row in clean.values())
    assert all(not git(path, "status", "--porcelain") for path in paths)

    (remotes[back] / "tracked").write_text("remote")
    commit(remotes[back], "Remote")
    # Git still has the old remote tip. A clean branch can fast-forward later.
    before = snapshot(back)
    assert git(back, "rev-parse", "@{u}") == git(back, "rev-parse", "HEAD")
    behind = inspect(central, ok=True)
    assert behind["back"]["behind"] == 1
    assert not behind["back"]["issues"]
    assert snapshot(back) == before

    for path in (lib, front):
        (path / "tracked").write_text("local")
        commit(path, "Local")
    (remotes[front] / "tracked").write_text("remote")
    commit(remotes[front], "Remote")
    before = snapshot(front)
    rows = inspect(central, ok=False)
    assert snapshot(front) == before
    assert rows["lib"]["ahead"] == 1
    assert "unpushed" in rows["lib"]["issues"]
    assert rows["front"]["branch"] == "main"
    assert rows["front"]["upstream"] == "team/base/dev"
    assert (rows["front"]["ahead"], rows["front"]["behind"]) == (1, 1)
    assert "diverged" in rows["front"]["issues"]

    (central / "tracked").write_text("staged")
    git(central, "add", "tracked")
    (central / "tracked").write_text("unstaged")
    (lib / "new file").write_text("pending")
    back.rename(tmp_path / "elsewhere")
    before = [snapshot(path) for path in paths[:-1]]
    rows = inspect(central, ok=False)
    assert rows["central"]["changes"] == ["MM tracked"]
    assert "uncommitted" in rows["central"]["issues"]
    assert rows["lib"]["changes"] == ["?? new file"]
    assert set(rows["lib"]["issues"]) == {"untracked", "unpushed"}
    assert "diverged" in rows["front"]["issues"]
    assert rows["back"]["issues"] == ["missing"]
    assert [snapshot(path) for path in paths[:-1]] == before
    assert (lib / "new file").read_text() == "pending"
    assert not back.exists()
    assert not (tmp_path / "calls").exists()


def test_unknown_branch_states_block_preparation(tmp_path):
    central = tmp_path / "central"
    init(central)
    install(central)
    names = ["empty", "plain", "detached", "local", "deleted", "offline"]
    manifest = {
        "schema_version": "1.0",
        "workspace": {"id": "demo", "name": "Demo"},
        "members": [{"id": name, "path": f"../{name}"} for name in names],
    }
    (central / ".specify/workspace.yml").write_text(yaml.safe_dump(manifest))
    publish(central)
    for name in names:
        path = tmp_path / name
        path.mkdir()
        if name == "plain":
            continue
        git(path, "init", "-q", "-b", "main")
        if name == "empty":
            continue
        remote = publish(path)
        if name == "detached":
            git(path, "switch", "--detach")
        elif name == "local":
            git(path, "branch", "--unset-upstream")
        elif name == "deleted":
            git(remote, "branch", "-m", "other")
        elif name == "offline":
            remote.rename(tmp_path / "moved")

    rows = inspect(central, ok=False)
    assert not rows["central"]["issues"]
    assert rows["empty"]["issues"] == ["unborn"]
    assert rows["plain"]["issues"] == ["not-a-checkout"]
    assert rows["detached"]["issues"] == ["detached"]
    assert rows["local"]["issues"] == ["no-upstream"]
    assert rows["deleted"]["issues"] == ["missing-upstream"]
    assert rows["offline"]["issues"] == ["remote-unavailable"]


def test_uncloned_member_inside_central_is_not_a_shared_checkout(tmp_path):
    central = tmp_path / "central"
    init(central)
    install(central)
    (central / "members/lib").mkdir(parents=True)
    manifest = {
        "schema_version": "1.0",
        "workspace": {"id": "demo", "name": "Demo"},
        "members": [
            {"id": "verify", "path": "members/lib"},
            {"id": "lib", "path": "members/lib", "url": "../library.git"},
        ],
    }
    (central / ".specify/workspace.yml").write_text(yaml.safe_dump(manifest))
    publish(central)
    rows = inspect(central, ok=False)
    assert rows["central"]["members"] == []
    assert rows["lib"]["members"] == ["verify", "lib"]
    assert rows["lib"]["issues"] == ["not-a-checkout"]
    assert not (central / "members/lib/.git").exists()


CONFIG = ".specify/extensions/crossrepo/crossrepo-config.yml"
FEATURE_BRANCH = "feat/123/new-widget"


def branch_workspace(tmp_path):
    central, _ = workspace(tmp_path, "lib", "back")
    lib, back = tmp_path / "lib", tmp_path / "back"
    manifest = central / ".specify/workspace.yml"
    data = yaml.safe_load(manifest.read_text())
    data["members"].append({"id": "verify", "path": "../lib"})
    manifest.write_text(yaml.safe_dump(data))
    (central / CONFIG).write_text("base_branch: main\nmember_bases:\n  lib: stable\n")
    paths = (central, lib, back)
    remotes = {path: publish(path) for path in paths}
    git(lib, "branch", "-m", "stable")
    for path in paths:
        git(path, "switch", "-qc", "previous")
        git(path, "push", "-qu", "team", "previous")
    return paths, remotes


def prepare(central, feature=FEATURE_BRANCH, *, apply=True, ok=False, base=None):
    args = ["--feature", feature]
    if base:
        args.extend(["--base", base])
    if apply:
        args.append("--apply")
    report = json.loads(run(central, "python3", PREPARE, *args, ok=ok))
    assert report["can_prepare"] is ok
    assert report["prepared"] is (ok and apply)
    assert report["feature"] == feature
    return {Path(row["path"]).name: row for row in report["repositories"]}


def test_last_member_collision_prevents_all_branch_changes(tmp_path):
    paths, remotes = branch_workspace(tmp_path)
    central, lib, back = paths
    git(remotes[back], "branch", FEATURE_BRANCH)
    before = [snapshot(path) for path in paths]
    rows = prepare(central)
    assert "remote-collision" in rows["back"]["issues"]
    assert [snapshot(path) for path in paths] == before

    git(lib, "branch", "another")
    before = [snapshot(path) for path in paths]
    assert "local-collision" in prepare(central, "another")["lib"]["issues"]
    assert "local-collision" in prepare(central, "another/sub")["lib"]["issues"]
    assert "remote-collision" in prepare(central, "feat/123")["back"]["issues"]
    assert [snapshot(path) for path in paths] == before


def test_preview_then_create_from_live_bases_once_per_checkout(tmp_path):
    paths, remotes = branch_workspace(tmp_path)
    central, lib, back = paths
    for remote in remotes.values():
        (remote / "tracked").write_text("fresh")
        commit(remote, "Advance base")
    before = [snapshot(path) for path in paths]
    rows = prepare(central, apply=False, ok=True)
    assert [snapshot(path) for path in paths] == before
    assert rows["lib"]["members"] == ["lib", "verify"]
    assert rows["lib"]["base"]["branch"] == "stable"
    assert rows["central"]["base"]["branch"] == "main"

    (back / "pending").write_text("new work after preview")
    assert "untracked" in prepare(central)["back"]["issues"]
    assert all(git(path, "branch", "--show-current") == "previous" for path in paths)
    (back / "pending").unlink()

    rows = prepare(central, ok=True)
    for path in paths:
        tip = git(remotes[path], "rev-parse", "HEAD")
        base = "stable" if path == lib else "main"
        assert rows[path.name]["base"]["revision"] == tip
        assert git(path, "rev-parse", base) == tip
        assert git(path, "rev-parse", "HEAD") == tip
        assert git(path, "branch", "--show-current") == FEATURE_BRANCH
        assert (path / "tracked").read_text() == "fresh"
        assert not git(path, "status", "--porcelain")
        assert not git(remotes[path], "branch", "--list", FEATURE_BRANCH)
    assert not (tmp_path / "calls").exists()


def test_unchecked_out_base_and_unknown_bases_block_the_workspace(tmp_path):
    paths, remotes = branch_workspace(tmp_path)
    central, lib, back = paths
    git(lib, "switch", "-q", "stable")
    (lib / "local").write_text("preserve")
    commit(lib, "Unpushed")
    git(lib, "switch", "-q", "previous")
    before = [snapshot(path) for path in paths]
    assert "base-unpushed" in prepare(central)["lib"]["issues"]
    (remotes[lib] / "other").write_text("diverged")
    commit(remotes[lib], "Diverge")
    assert "base-diverged" in prepare(central)["lib"]["issues"]
    assert "missing-base" in prepare(central, base="absent")["back"]["issues"]
    assert [snapshot(path) for path in paths] == before


def test_remote_only_base_and_invalid_inputs(tmp_path):
    central = tmp_path / "central"
    init(central)
    install(central)
    (central / ".specify/workspace.yml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "workspace": {"id": "demo", "name": "Demo"},
                "members": [{"id": "lib", "path": "../lib"}],
            }
        )
    )
    lib = tmp_path / "lib"
    git(central, "init", "-q", "-b", "main", str(lib))
    paths = (central, lib)
    for path in paths:
        git(publish(path), "branch", "release/current")
    before = [snapshot(path) for path in paths]
    assert "base_branch" in run(
        central, "python3", PREPARE, "--feature", FEATURE_BRANCH, "--apply", ok=False
    )
    for invalid in ("-bad", "one..two", "@{-1}", "HEAD"):
        assert "Invalid branch" in run(
            central,
            "python3",
            PREPARE,
            "--feature=" + invalid,
            "--base",
            "main",
            "--apply",
            ok=False,
        )
    assert [snapshot(path) for path in paths] == before
    prepare(central, base="release/current", ok=True)
    for path in paths:
        assert git(path, "branch", "--show-current") == FEATURE_BRANCH
        assert (
            git(path, "rev-parse", "--abbrev-ref", "release/current@{u}")
            == "team/release/current"
        )


def test_recheck_after_base_switch_catches_a_new_collision(tmp_path):
    paths, remotes = branch_workspace(tmp_path)
    central, _, back = paths
    hook = back / ".git/hooks/post-checkout"
    hook.write_text(f'#!/bin/sh\ngit -C "../back remote" branch {FEATURE_BRANCH}\n')
    hook.chmod(0o755)
    rows = prepare(central)
    assert rows["back"]["issues"] == ["remote-collision"]
    assert git(remotes[back], "branch", "--list", FEATURE_BRANCH)
    for path in paths:
        assert rows[path.name]["stage"] == "base-ready"
        assert not git(path, "branch", "--list", FEATURE_BRANCH)


def test_partial_failure_reports_actual_checkout_and_keeps_new_work(tmp_path):
    paths, _ = branch_workspace(tmp_path)
    central, lib, back = paths
    hook = lib / ".git/hooks/post-checkout"
    hook.write_text(f"""#!/bin/sh
if [ "$(git branch --show-current)" = "{FEATURE_BRANCH}" ]; then
    echo new > pending
fi
""")
    hook.chmod(0o755)
    rows = prepare(central)
    assert rows["central"]["stage"] == "feature-ready"
    assert rows["lib"]["issues"] == ["checkout-changed"]
    assert rows["lib"]["current_branch"] == FEATURE_BRANCH
    assert (lib / "pending").read_text() == "new\n"
    assert rows["back"]["stage"] == "base-ready"
    assert git(back, "branch", "--show-current") == "main"
    assert not git(back, "branch", "--list", FEATURE_BRANCH)


def test_conflicting_shared_bases_and_changed_workspace_stop_setup(tmp_path):
    paths, remotes = branch_workspace(tmp_path)
    central, lib, back = paths
    settings = central / CONFIG
    initial = settings.read_text()
    settings.write_text(initial + "  verify: main\n")
    failure = run(
        central, "python3", PREPARE, "--feature", FEATURE_BRANCH, "--apply", ok=False
    )
    assert "Conflicting base branches" in failure
    settings.write_text(initial)
    assert all(git(path, "branch", "--show-current") == "previous" for path in paths)

    remote = remotes[central]
    manifest = remote / ".specify/workspace.yml"
    data = yaml.safe_load(manifest.read_text())
    data["members"].append({"id": "new-client", "path": "../new-client"})
    manifest.write_text(yaml.safe_dump(data))
    commit(remote, "Add a member")
    rows = prepare(central)
    assert rows["central"]["issues"] == ["workspace-changed"]
    assert rows["central"]["current_branch"] == "main"
    assert all(
        git(path, "branch", "--show-current") == "previous" for path in (lib, back)
    )
    assert all(not git(path, "branch", "--list", FEATURE_BRANCH) for path in paths)
