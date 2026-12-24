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
