"""Check Git and optionally create a feature branch in every checkout."""

import argparse
import importlib
import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

CONFIG = Path(".specify/extensions/crossrepo/crossrepo-config.yml")


@dataclass
class Base:
    branch: str
    remote: str
    target: str
    revision: str
    local_revision: str | None


@dataclass
class Checkout:
    path: str
    members: list[str] = field(default_factory=list)
    branch: str | None = None
    revision: str | None = None
    current_branch: str | None = None
    upstream: str | None = None
    ahead: int | None = None
    behind: int | None = None
    changes: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    base: Base | None = None
    stage: str = "inspection"


class GitError(Exception):
    pass


def git(
    path: Path, *args: str, error: str = "git-error", index: str | None = None
) -> str:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    if index:
        env["GIT_INDEX_FILE"] = index
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=path,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=60,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        # Remote diagnostics may contain credentials. Report the failed check.
        raise GitError(error) from exc
    return os.fsdecode(result.stdout).removesuffix("\n")


def tracking_branch(path: Path, ref: str) -> tuple[str, str]:
    tracking = git(
        path,
        "for-each-ref",
        "--format=%(upstream:remotename)%00%(upstream:remoteref)",
        ref,
    )
    remote, _, target = tracking.partition("\0")
    if not remote or remote == "." or not target.startswith("refs/heads/"):
        raise GitError("no-upstream")
    return remote, target


def remote_heads(path: Path, remote: str, *patterns: str) -> dict[str, str]:
    refs = git(
        path,
        "ls-remote",
        "--heads",
        "--",
        remote,
        *patterns,
        error="remote-unavailable",
    )
    return {name: oid for oid, name in (line.split("\t") for line in refs.splitlines())}


def compare_branch(path: Path, row: Checkout):
    ref = git(path, "symbolic-ref", "--quiet", "HEAD", error="detached")
    row.branch = ref.removeprefix("refs/heads/")
    head = git(path, "rev-parse", "--verify", "HEAD", error="unborn")
    row.revision = head
    remote, target = tracking_branch(path, ref)
    row.upstream = f"{remote}/{target.removeprefix('refs/heads/')}"
    tip = remote_heads(path, remote, target).get(target)
    if not tip:
        raise GitError("missing-upstream")

    row.ahead, row.behind = compare_tips(path, remote, head, tip)
    if row.ahead:
        row.issues.append("diverged" if row.behind else "unpushed")


def compare_tips(path: Path, remote: str, head: str, tip: str) -> tuple[int, int]:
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
    ahead, behind = counts.split()
    return int(ahead), int(behind)


def changes(path: Path) -> list[str]:
    status = git(
        path,
        "status",
        "--porcelain=v1",
        "-z",
        "--no-renames",
        "--untracked-files=all",
        "--ignore-submodules=none",
    )
    return status.split("\0")[:-1]


def inspect_checkout(path: Path, row: Checkout):
    row.changes = changes(path)
    if any(not entry.startswith("?? ") for entry in row.changes):
        row.issues.append("uncommitted")
    if any(entry.startswith("?? ") for entry in row.changes):
        row.issues.append("untracked")
    compare_branch(path, row)


def workspace_checkouts() -> list[Checkout]:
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

    return list(rows.values())


def inspect_workspace() -> list[Checkout]:
    rows = workspace_checkouts()
    for row in rows:
        if row.issues:
            continue
        try:
            inspect_checkout(Path(row.path), row)
        except GitError as exc:
            row.issues.append(str(exc))
    return rows


def validate_branch(name: str):
    try:
        # A full ref avoids expanding checkout syntax such as @{-1}.
        if not isinstance(name, str) or name.startswith("-") or name == "HEAD":
            raise ValueError
        git(Path.cwd(), "check-ref-format", f"refs/heads/{name}")
    except (GitError, ValueError) as exc:
        raise ValueError(f"Invalid branch name {name!r}.") from exc


def base_names(rows: list[Checkout], override: str | None) -> list[str]:
    config = yaml.safe_load(CONFIG.read_text())
    if not isinstance(config, dict) or config.keys() - {"base_branch", "member_bases"}:
        raise ValueError(f"Expected base_branch and member_bases in {CONFIG}.")
    default = override if override is not None else config.get("base_branch")
    if not default:
        raise ValueError(f"Set base_branch in {CONFIG} or supply --base.")
    validate_branch(default)
    members = config.get("member_bases", {})
    known = {member for row in rows for member in row.members}
    if not isinstance(members, dict) or members.keys() - known:
        raise ValueError(f"Use workspace member IDs in member_bases in {CONFIG}.")
    for value in members.values():
        validate_branch(value)
    names = []
    for row in rows:
        explicit = {members[m] for m in row.members if m in members}
        if row is rows[0]:
            explicit.add(default)
        if len(explicit) > 1:
            raise ValueError(f"Conflicting base branches for {row.path}.")
        names.append(next(iter(explicit), default))
    return names


def check_branches(row: Checkout, branch: str, feature: str):
    path = Path(row.path)
    local = dict(
        line.split("\t")
        for line in git(
            path, "for-each-ref", "--format=%(refname)%09%(objectname)", "refs/heads/"
        ).splitlines()
    )
    remotes = {
        name: remote_heads(path, name) for name in git(path, "remote").splitlines()
    }

    # Git cannot store both a branch and a directory with the same name.
    def collides(ref: str) -> bool:
        wanted = f"refs/heads/{feature}"
        return (
            ref == wanted
            or ref.startswith(wanted + "/")
            or wanted.startswith(ref + "/")
        )

    if any(map(collides, local)):
        row.issues.append("local-collision")
    if any(collides(ref) for heads in remotes.values() for ref in heads):
        row.issues.append("remote-collision")

    target = f"refs/heads/{branch}"
    head = local.get(target)
    if head:
        remote, target = tracking_branch(path, target)
    else:
        matches = [name for name, heads in remotes.items() if target in heads]
        if len(matches) != 1:
            raise GitError("ambiguous-base" if matches else "missing-base")
        remote = matches[0]
    tip = remotes.get(remote, {}).get(target)
    if not tip:
        raise GitError("missing-base")
    row.base = Base(branch, remote, target, tip, head)
    if head and head != tip:
        ahead, behind = compare_tips(path, remote, head, tip)
        if ahead:
            row.issues.append("base-diverged" if behind else "base-unpushed")


def verify(path: Path, branch: str, revision: str):
    if (
        git(path, "symbolic-ref", "HEAD") != f"refs/heads/{branch}"
        or git(path, "rev-parse", "HEAD") != revision
        or changes(path)
    ):
        raise GitError("checkout-changed")


def update_base(row: Checkout, base: Base):
    path = Path(row.path)
    assert row.branch and row.revision
    verify(path, row.branch, row.revision)
    git(
        path,
        "fetch",
        "--no-tags",
        "--no-prune",
        "--no-recurse-submodules",
        "--no-write-fetch-head",
        "--",
        base.remote,
        base.target,
        error="base-fetch-failed",
    )
    switch = ("switch", "--no-overwrite-ignore", "--no-recurse-submodules")
    verify(path, row.branch, row.revision)
    if base.local_revision:
        if row.branch != base.branch:
            git(
                path,
                *switch,
                "--no-guess",
                "--",
                base.branch,
                error="base-switch-failed",
            )
        verify(path, base.branch, base.local_revision)
    else:
        tracking = f"refs/remotes/{base.remote}/{base.branch}"
        git(
            path,
            *switch,
            "--track",
            "-c",
            base.branch,
            tracking,
            error="base-switch-failed",
        )
    if git(path, "rev-parse", "--verify", "@{upstream}") != base.revision:
        raise GitError("base-changed")
    if base.local_revision and base.local_revision != base.revision:
        git(
            path,
            "merge",
            "--ff-only",
            "--no-overwrite-ignore",
            "--no-autostash",
            base.revision,
            error="base-update-failed",
        )
    verify(path, base.branch, base.revision)
    row.stage = "base-ready"


def apply_branches(rows: list[Checkout], feature: str):
    # Finish each pass across the workspace before starting the next one.
    before = {
        file: file.read_bytes() for file in (CONFIG, Path(".specify/workspace.yml"))
    }
    try:
        for row in rows:
            assert row.base
            update_base(row, row.base)
            if row is rows[0] and any(
                not file.is_file() or file.read_bytes() != content
                for file, content in before.items()
            ):
                raise GitError("workspace-changed")
        for row in rows:
            base = row.base
            assert base
            check_branches(row, base.branch, feature)
            if (
                row.base is None
                or row.base.revision != base.revision
                or row.base.remote != base.remote
                or row.base.target != base.target
            ):
                raise GitError("base-changed")
            verify(Path(row.path), base.branch, base.revision)
        if any(row.issues for row in rows):
            return
        for row in rows:
            assert row.base
            path = Path(row.path)
            verify(path, row.base.branch, row.base.revision)
            git(
                path,
                "switch",
                "--no-track",
                "--no-recurse-submodules",
                "--no-overwrite-ignore",
                "-c",
                feature,
                row.base.revision,
                error="feature-create-failed",
            )
            verify(path, feature, row.base.revision)
            row.stage = "feature-ready"
    except GitError as exc:
        row.issues.append(str(exc))


def report_result(rows: list[Checkout], feature: str):
    # A hook can fail or change files after Git switches branches.
    for row in rows:
        path = Path(row.path)
        try:
            row.current_branch = git(
                path, "symbolic-ref", "--quiet", "HEAD"
            ).removeprefix("refs/heads/")
            row.changes = changes(path)
            if row.stage == "feature-ready":
                assert row.base
                if (
                    row.current_branch != feature
                    or row.changes
                    or git(path, "rev-parse", "HEAD") != row.base.revision
                ):
                    raise GitError("checkout-changed")
        except GitError as exc:
            row.issues.append(str(exc))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--feature", help="Check this feature branch name in every repository"
    )
    parser.add_argument("--base", help="Override the common base branch for this run")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Update bases and create the feature branches",
    )
    args = parser.parse_args()
    if args.feature is None and (args.apply or args.base is not None):
        parser.error("--apply and --base require --feature")
    rows = inspect_workspace()
    if args.feature is not None:
        validate_branch(args.feature)
        for row, name in zip(rows, base_names(rows, args.base), strict=True):
            if row.issues:
                continue
            try:
                check_branches(row, name, args.feature)
            except GitError as exc:
                row.issues.append(str(exc))
        if args.apply and not any(row.issues for row in rows):
            apply_branches(rows, args.feature)
            report_result(rows, args.feature)

    ready = all(not row.issues for row in rows)
    print(
        json.dumps(
            {
                "can_prepare": ready,
                "feature": args.feature,
                "prepared": ready and args.apply,
                "repositories": [asdict(row) for row in rows],
            }
        )
    )
    return 0 if ready else 1


if __name__ == "__main__":
    # Loading the installed modules must not create untracked files.
    sys.dont_write_bytecode = True
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        yaml.YAMLError,
    ) as exc:
        sys.exit(f"Crossrepo preparation failed: {exc}")
