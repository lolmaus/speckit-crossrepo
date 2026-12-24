"""Inspect the central checkout and every member before branch preparation."""

import importlib
import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml


@dataclass
class Checkout:
    path: str
    members: list[str] = field(default_factory=list)
    branch: str | None = None
    upstream: str | None = None
    ahead: int | None = None
    behind: int | None = None
    changes: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


class GitError(Exception):
    pass


def git(path: Path, *args: str, error: str = "git-error") -> str:
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=path,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=60,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        # Remote diagnostics may contain credentials. Report the failed check.
        raise GitError(error) from exc
    return os.fsdecode(result.stdout).removesuffix("\n")


def compare_branch(path: Path, row: Checkout):
    ref = git(path, "symbolic-ref", "--quiet", "HEAD", error="detached")
    row.branch = ref.removeprefix("refs/heads/")
    head = git(path, "rev-parse", "--verify", "HEAD", error="unborn")
    tracking = git(
        path,
        "for-each-ref",
        "--format=%(upstream:remotename)%00%(upstream:remoteref)",
        ref,
    )
    remote, _, target = tracking.partition("\0")
    if not remote or remote == "." or not target.startswith("refs/heads/"):
        raise GitError("no-upstream")
    row.upstream = f"{remote}/{target.removeprefix('refs/heads/')}"
    refs = git(
        path, "ls-remote", "--refs", "--", remote, target, error="remote-unavailable"
    )
    tips = {name: oid for oid, name in (line.split("\t") for line in refs.splitlines())}
    tip = tips.get(target)
    if not tip:
        raise GitError("missing-upstream")

    # The tracking ref may be stale. Fetch objects without moving refs or FETCH_HEAD.
    if tip != head:
        git(
            path,
            "fetch",
            "--no-write-fetch-head",
            "--no-tags",
            "--no-prune",
            "--no-recurse-submodules",
            "--refmap=",
            "--",
            remote,
            tip,
            error="remote-unavailable",
        )
    counts = git(path, "rev-list", "--left-right", "--count", f"{head}...{tip}")
    row.ahead, row.behind = map(int, counts.split())
    if row.ahead:
        row.issues.append("diverged" if row.behind else "unpushed")


def inspect_checkout(path: Path, row: Checkout):
    status = git(
        path,
        "status",
        "--porcelain=v1",
        "-z",
        "--no-renames",
        "--untracked-files=all",
        "--ignore-submodules=none",
    )
    row.changes = status.split("\0")[:-1]
    if any(not entry.startswith("?? ") for entry in row.changes):
        row.issues.append("uncommitted")
    if any(entry.startswith("?? ") for entry in row.changes):
        row.issues.append("untracked")
    compare_branch(path, row)


def inspect_workspace() -> list[Checkout]:
    # Import the installed parser only after checking its pinned contents.
    import check

    check.check_central()
    sys.path.insert(0, str(check.WORKFLOWS / "steps/multirepo-implement"))
    workspace = importlib.import_module("workspace").load_workspace(Path.cwd())
    paths: dict[Path, list[str]] = {workspace.root: []}
    clone_targets = set()
    for member in workspace.members:
        paths.setdefault(member.path, []).append(member.id)
        if member.url:
            clone_targets.add(member.path)

    rows: dict[Path, Checkout] = {}
    for path, members in paths.items():
        try:
            if not path.is_dir():
                raise GitError("missing")
            root = Path(
                git(path, "rev-parse", "--show-toplevel", error="not-a-checkout")
            )
            # A clone target inside another repository needs its own checkout.
            if path in clone_targets and path != root:
                raise GitError("not-a-checkout")
        except GitError as exc:
            rows[path] = Checkout(str(path), members, issues=[str(exc)])
            continue
        rows.setdefault(root, Checkout(str(root))).members.extend(members)

    for root, row in rows.items():
        if row.issues:
            continue
        try:
            inspect_checkout(root, row)
        except GitError as exc:
            row.issues.append(str(exc))
    return list(rows.values())


if __name__ == "__main__":
    # Loading the installed modules must not create untracked files.
    sys.dont_write_bytecode = True
    try:
        rows = inspect_workspace()
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        yaml.YAMLError,
    ) as exc:
        sys.exit(f"Crossrepo preparation failed: {exc}")
    ready = all(not row.issues for row in rows)
    print(
        json.dumps(
            {"can_prepare": ready, "repositories": [asdict(row) for row in rows]}
        )
    )
    sys.exit(0 if ready else 1)
