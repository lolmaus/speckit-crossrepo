"""Transfer a feature through dedicated Git branches and claim it with a fast-forward push."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

from prepare import (
    GitError,
    base_names,
    changes,
    git,
    remote_heads,
    tracking_branch,
    validate_branch,
    workspace_checkouts,
)
from review import require


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


@dataclass
class Repo:
    path: Path
    members: list
    remote: str
    base: str
    destination: str

    def run(self, *args, **kwargs):
        return git(self.path, *args, **kwargs)

    def tip(self, ref):
        return remote_heads(self.path, self.remote, ref).get(ref)

    def fetch(self, ref):
        tip = self.tip(ref)
        require(tip, f"Missing {ref} in {self.path}.")
        self.run(
            "fetch",
            "--no-write-fetch-head",
            "--no-tags",
            "--no-recurse-submodules",
            "--refmap=",
            "--",
            self.remote,
            ref,
            error=f"Cannot fetch {ref}.",
        )
        self.run("cat-file", "-e", f"{tip}^{{commit}}", error=f"Cannot retrieve {ref}.")
        return tip

    def push(self, revision, ref):
        self.run(
            "push",
            "--no-follow-tags",
            "--recurse-submodules=no",
            "--",
            self.remote,
            f"{revision}:{ref}",
            error=f"Push rejected for {ref}. Check the remote claim and partial transfers.",
        )
        require(
            self.tip(ref) == revision,
            f"Unconfirmed push to {ref}. Check the remote claim.",
        )

    def snapshot(self, include):
        # Build the worktree tree in a separate index. Never stage unreviewed new files.
        head = self.run("rev-parse", "HEAD")
        stage = self.run("write-tree", error="Cannot snapshot the index.")
        with tempfile.TemporaryDirectory() as tmp:
            index = str(Path(tmp) / "index")
            self.run("read-tree", stage, index=index)
            self.run("add", "-u", "--", ".", index=index)
            if include:
                self.run("--literal-pathspecs", "add", "--", *include, index=index)
            work = self.run("write-tree", index=index)
        return head, stage, work

    def read_snapshot(self, ref):
        work = self.fetch(ref)
        return (
            self.run("rev-parse", f"{work}~2"),
            self.run("rev-parse", f"{work}^1^{{tree}}"),
            self.run("rev-parse", f"{work}^{{tree}}"),
        )

    def send(self, ref, trees):
        head, stage, work = trees
        if not self.tip(ref):
            first = self.run(
                "commit-tree", stage, "-p", head, "-m", "Save staged changes"
            )
            last = self.run(
                "commit-tree", work, "-p", first, "-m", "Save working files"
            )
            self.push(last, ref)
        require(self.read_snapshot(ref) == trees, f"Snapshot mismatch in {self.path}.")


def repositories(base):
    rows = workspace_checkouts()
    repos = []
    for row, name in zip(rows, base_names(rows, base), strict=True):
        require(not row.issues, f"{row.path}: {row.issues}")
        path = Path(row.path)
        remote, _ = tracking_branch(path, f"refs/heads/{name}")
        url = git(path, "remote", "get-url", "--all", "--", remote)
        push = git(path, "remote", "get-url", "--push", "--all", "--", remote)
        require(url == push and "\n" not in url, "Ambiguous push destination.")
        require(
            git(
                path,
                "config",
                "--bool",
                "--default=false",
                "--get",
                f"remote.{remote}.mirror",
            )
            == "false",
            "Mirror remote.",
        )
        repos.append(
            Repo(
                path, sorted(row.members), remote, name, digest([row.path, remote, url])
            )
        )
    return repos


def read_record(central, ref, branch):
    if not central.tip(ref):
        return None, {}
    tip = central.fetch(ref)
    path = central.run("ls-tree", "-rz", "--name-only", tip).removesuffix("\0")
    require(
        path.endswith("/handoff.json") and "\0" not in path,
        "Unexpected handoff branch.",
    )
    record = json.loads(central.run("show", f"{tip}:{path}"))
    require(
        record["branch"] == branch and path == record["feature"] + "/handoff.json",
        "Wrong handoff record.",
    )
    return tip, record


def write_record(central, ref, previous, record):
    with tempfile.TemporaryDirectory() as tmp:
        index = str(Path(tmp) / "index")
        note = Path(tmp) / "record"
        note.write_text(json.dumps(record, indent=2) + "\n")
        blob = central.run("hash-object", "-w", str(note))
        path = record["feature"] + "/handoff.json"
        central.run(
            "update-index", "--add", "--cacheinfo", "100644", blob, path, index=index
        )
        tree = central.run("write-tree", index=index)
    parent = ["-p", previous] if previous else []
    commit = central.run(
        "commit-tree", tree, *parent, "-m", f"Record {record['state']} handoff"
    )
    central.push(commit, ref)


def identity(repo, session):
    return dict(
        session=session,
        developer=repo.run("var", "GIT_AUTHOR_IDENT").rsplit(" ", 2)[0],
        time=datetime.now(UTC).isoformat(),
    )


def check_owner(record, session):
    if record:
        require(record["state"] == "claimed", "Work handed off. Run pickup first.")
        require(record["session"] == session, "Another session claimed this feature.")


def current(repo, branch):
    require(branch != repo.base, "Cannot transfer the base branch.")
    directory = Path(repo.run("rev-parse", "--absolute-git-dir"))
    for marker in (
        "MERGE_HEAD",
        "CHERRY_PICK_HEAD",
        "REVERT_HEAD",
        "rebase-apply",
        "rebase-merge",
        "sequencer",
    ):
        require(
            not (directory / marker).exists(),
            f"Git operation in progress in {repo.path}.",
        )
    return repo.run("symbolic-ref", "--short", "HEAD", error="Detached checkout.")


def handoff(args, repos, ref, previous):
    central = repos[0]
    feature = args.feature.resolve().relative_to(central.path)
    require(
        feature.parts and (feature / "spec.md").is_file(),
        "Select the central feature directory.",
    )
    note = args.note.read_text().strip()
    require(note, "Supply the handoff note.")
    files: dict[Path, list[str]] = {r.path: [] for r in repos}
    files[central.path].extend(args.include_central)
    for name, file in args.include:
        matches = [r for r in repos if name in r.members]
        require(len(matches) == 1, f"Unknown member {name}.")
        files[matches[0].path].append(file)
    feature_ref = f"refs/heads/{args.branch}"
    reports, snapshots = [], []
    for repo in repos:
        require(
            current(repo, args.branch) == args.branch, f"Wrong branch in {repo.path}."
        )
        status = changes(repo.path)
        include = sorted(files[repo.path])
        require(
            all(f"?? {file}" in status for file in include),
            "Select individual untracked files.",
        )
        remote = repo.tip(feature_ref)
        if remote:
            repo.fetch(feature_ref)
            repo.run(
                "merge-base",
                "--is-ancestor",
                remote,
                "HEAD",
                error="Remote feature advanced.",
            )
        trees = repo.snapshot(include)
        if repo is central:
            repo.run(
                "cat-file",
                "-e",
                f"{trees[2]}:{feature}/spec.md",
                error="Include the new feature specification.",
            )
        snapshots.append((trees, remote))
        reports.append(
            dict(
                members=repo.members,
                include=include,
                changes=status,
                head=trees[0],
                remote=remote,
            )
        )
    data = dict(
        feature=str(feature),
        branch=args.branch,
        note=note,
        members=[r.members for r in repos],
        include=[sorted(files[r.path]) for r in repos],
        sender=args.session,
        previous=previous,
    )
    key = digest([data, snapshots])
    approval = digest([key, [r.destination for r in repos]])
    if not args.approved:
        return dict(approval=approval, repositories=reports)
    require(approval == args.approved, "Stale handoff preview.")
    snapshot = f"refs/heads/crossrepo/snapshots/{key}"
    for repo, (trees, _) in zip(repos, snapshots, strict=True):
        try:
            repo.send(snapshot, trees)
        except GitError as exc:
            raise GitError(
                f"Partial transfer of {snapshot} stopped at {repo.path}: {exc}"
            ) from exc
    for repo, (trees, tip) in zip(repos, snapshots, strict=True):
        require(
            repo.snapshot(files[repo.path]) == trees and repo.tip(feature_ref) == tip,
            f"Work changed in {repo.path}. Check partial transfers.",
        )
    record = dict(
        data=data,
        branch=args.branch,
        feature=str(feature),
        state="available",
        handoff=key,
        sent=identity(central, args.session),
    )
    write_record(central, ref, previous, record)
    return dict(state="available", handoff=key, branch=ref.removeprefix("refs/heads/"))


def preflight(repo, branch, trees, include):
    head, stage, work = trees
    active = current(repo, branch)
    status = changes(repo.path)
    untracked = [item[3:] for item in status if item.startswith("?? ")]
    if active == branch and repo.run("rev-parse", "HEAD") == head:
        if (
            all(file in untracked for file in include)
            and repo.snapshot(include) == trees
        ):
            return True
    require(not status, f"Unrelated work in {repo.path}.")
    additions = repo.run(
        "diff", "--no-renames", "--name-only", "-z", "--diff-filter=A", "HEAD", work
    )
    for name in additions.split("\0")[:-1]:
        target = repo.path / name
        require(
            not target.exists() and not target.is_symlink(),
            f"Local file collision in {repo.path}: {name}",
        )
    ref = f"refs/heads/{branch}"
    if repo.run("branch", "--list", branch):
        repo.run(
            "merge-base",
            "--is-ancestor",
            ref,
            head,
            error=f"Divergent feature in {repo.path}.",
        )
    repo.run(
        "read-tree",
        "--dry-run",
        "-m",
        "-u",
        "HEAD",
        work,
        error=f"Cannot safely restore {repo.path}.",
    )
    return False


def restore(repo, branch, trees, include, published):
    if preflight(repo, branch, trees, include):
        return
    head, stage, work = trees
    create = repo.run("branch", "--list", branch) == ""
    repo.run(
        "switch",
        "--no-overwrite-ignore",
        "--no-guess",
        *(["-c", branch, head] if create else ["--", branch]),
    )
    if repo.run("rev-parse", "HEAD") != head:
        repo.run("merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", head)
    if published:
        repo.run(
            "fetch",
            "--no-tags",
            "--no-write-fetch-head",
            "--",
            repo.remote,
            f"refs/heads/{branch}",
        )
        repo.run(
            "branch",
            f"--set-upstream-to=refs/remotes/{repo.remote}/{branch}",
            "--",
            branch,
        )
    require(not changes(repo.path), f"Checkout changed in {repo.path}.")
    repo.run("read-tree", "-m", "-u", head, work)
    repo.run("read-tree", stage)
    require(repo.snapshot(include) == trees, f"Incomplete restore in {repo.path}.")


def select_feature(central, feature):
    """Use Spec Kit's checkout-local pointer, even before a plan exists."""
    if os.environ.get("SPECIFY_FEATURE_NO_PERSIST") in ("1", "true"):
        return
    directory = (central.path / feature).resolve()
    require(
        directory.is_relative_to(central.path) and (directory / "spec.md").is_file(),
        "Check the restored feature directory.",
    )
    pointer = central.path / ".specify/feature.json"
    central.run(
        "check-ignore",
        "--quiet",
        "--",
        ".specify/feature.json",
        error="Expected .specify/feature.json to be ignored and untracked.",
    )
    require(not pointer.is_symlink(), "Unexpected feature pointer symlink.")
    with tempfile.TemporaryDirectory(dir=pointer.parent) as tmp:
        target = Path(tmp) / pointer.name
        target.write_text(json.dumps({"feature_directory": feature}) + "\n")
        target.replace(pointer)


def pickup(args, repos, ref, previous, record):
    require(previous, "Missing handoff.")
    key = record["handoff"]
    if record["state"] == "claimed":
        check_owner(record, args.session)
        require(args.action == "claim" and args.handoff == key, "Already claimed.")
        return record
    require(record["state"] == "available", "Unexpected handoff state.")
    data = record["data"]
    require(
        data["members"] == [r.members for r in repos], "Workspace membership changed."
    )
    entries = []
    for repo in repos:
        trees = repo.read_snapshot(f"refs/heads/crossrepo/snapshots/{key}")
        entries.append((trees, repo.tip(f"refs/heads/{args.branch}")))
    require(digest([data, entries]) == key, "Snapshot or remote branch changed.")
    ready = [
        preflight(r, args.branch, trees, files)
        for r, (trees, _), files in zip(repos, entries, data["include"], strict=True)
    ]
    if args.action == "claim":
        require(
            args.handoff == key and all(ready), "Restore this handoff before claiming."
        )
        record.update(
            state="claimed",
            session=args.session,
            claimed=identity(repos[0], args.session),
        )
        write_record(repos[0], ref, previous, record)
        return record
    approval = digest([key, args.session, [r.destination for r in repos]])
    if args.approved:
        require(args.approved == approval, "Stale pickup preview.")
        for repo, (trees, published), files in zip(
            repos, entries, data["include"], strict=True
        ):
            restore(repo, args.branch, trees, files, published)
        require(
            repos[0].tip(ref) == previous, "Handoff changed. Check the current claim."
        )
        select_feature(repos[0], data["feature"])
    return dict(
        approval=approval,
        handoff=key,
        feature=data["feature"],
        note=data["note"],
        members=data["members"],
        restored=bool(args.approved),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("handoff", "pickup", "claim", "guard"):
        sub = actions.add_parser(name, allow_abbrev=False)
        sub.add_argument("--branch", required=True)
        sub.add_argument("--session", required=True)
        sub.add_argument("--base")
        if name in ("pickup", "handoff"):
            sub.add_argument("--approved")
        if name == "handoff":
            sub.add_argument("--feature", type=Path, required=True)
            sub.add_argument("--note", type=Path, required=True)
            sub.add_argument("--include", nargs=2, action="append", default=[])
            sub.add_argument("--include-central", action="append", default=[])
        if name == "claim":
            sub.add_argument("--handoff", required=True)
    args = parser.parse_args()
    validate_branch(args.branch)
    require(
        not args.branch.startswith("crossrepo/"), "Use the delivery branch for pickup."
    )
    require(args.session.strip(), "Supply a unique session ID.")
    repos = repositories(args.base)
    ref = f"refs/heads/crossrepo/handoff/{args.branch}"
    previous, record = read_record(repos[0], ref, args.branch)
    if args.action in ("guard", "handoff"):
        check_owner(record, args.session)
        result = (
            handoff(args, repos, ref, previous)
            if args.action == "handoff"
            else dict(state=record.get("state", "active"))
        )
    else:
        result = pickup(args, repos, ref, previous, record)
    print(json.dumps(result))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        main()
    except (
        GitError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        ImportError,
        yaml.YAMLError,
    ) as exc:
        sys.exit(f"Crossrepo {sys.argv[1]} stopped: {exc}")
