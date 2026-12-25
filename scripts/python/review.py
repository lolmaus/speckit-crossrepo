"""Inspect feature branches or preview and apply one commit or push."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

from prepare import (
    GitError,
    base_names,
    changes,
    compare_tips,
    git,
    remote_heads,
    tracking_branch,
    validate_branch,
    workspace_checkouts,
)


def require(condition, reason):
    if not condition:
        raise GitError(reason)


def inspect(row, base, feature):
    """Use the base's remote for a new feature with no tracking branch."""
    path = Path(row.path)
    result = dict(
        path=row.path,
        members=row.members,
        base=base,
        push_status="unknown",
        issues=list(row.issues),
    )
    if row.issues:
        return result
    try:
        branch = git(
            path, "symbolic-ref", "--quiet", "--short", "HEAD", error="detached"
        )
        head = git(path, "rev-parse", "--verify", "HEAD")
        result.update(branch=branch, revision=head, changes=changes(path))
        require(branch == feature, "wrong-branch")
        require(feature != base, "base-branch")
        remote, target = tracking_branch(path, f"refs/heads/{base}")
        ref = f"refs/heads/{branch}"
        require(target != ref, "base-branch")
        result.update(remote=remote, target=target.removeprefix("refs/heads/"))
        upstream = git(path, "for-each-ref", "--format=%(upstream)", ref)
        if upstream:
            require(tracking_branch(path, ref) == (remote, ref), "unexpected-upstream")
        heads = remote_heads(path, remote, ref, target)
        tip = heads.get(ref)
        result.update(remote_revision=tip, base_revision=heads.get(target))
        require(target in heads, "missing-base")
        require(tip or not upstream, "missing-upstream")
        require(not tip or upstream, "remote-collision")
        # Keep the feature history visible even after all commits are pushed.
        base_tip = heads[target]
        compare_tips(path, remote, head, base_tip)
        git(path, "merge-base", head, base_tip, error="unrelated-history")
        commits = git(path, "rev-list", "--reverse", f"{base_tip}..{head}").splitlines()
        result.update(commits=commits, outgoing=commits, push_status="unpublished")
        if tip:
            ahead, behind = compare_tips(path, remote, head, tip)
            result.update(
                outgoing=git(
                    path, "rev-list", "--reverse", f"{tip}..{head}"
                ).splitlines(),
                push_status="unpushed" if ahead else "pushed",
            )
            if behind:
                result["push_status"] = "diverged" if ahead else "remote-ahead"
                raise GitError(result["push_status"])
    except GitError as exc:
        result["issues"].append(str(exc))
    return result


def proposal(action, report, message):
    path = Path(report["path"])
    remote = report["remote"]
    url = git(path, "remote", "get-url", "--all", "--", remote)
    push_url = git(path, "remote", "get-url", "--push", "--all", "--", remote)
    require(url == push_url and "\n" not in url, "ambiguous-push-destination")
    # Keep credentials out of the report. Bind approval to the actual destination.
    scope = [
        action,
        str(path),
        remote,
        url,
        report["branch"],
        report["target"],
        report["revision"],
        report["remote_revision"],
        report["base_revision"],
    ]
    if action == "commit":
        require(message.strip(), "empty-message")
        git_dir = Path(git(path, "rev-parse", "--absolute-git-dir"))
        for state in (
            "MERGE_HEAD",
            "CHERRY_PICK_HEAD",
            "REVERT_HEAD",
            "rebase-apply",
            "rebase-merge",
            "sequencer",
        ):
            require(not (git_dir / state).exists(), "operation-in-progress")
        tree = git(path, "write-tree", error="invalid-index")
        require(tree != git(path, "rev-parse", "HEAD^{tree}"), "nothing-staged")
        report.update(tree=tree, message=message)
        scope.extend([tree, message])
    else:
        require(report["outgoing"], "nothing-to-push")
        mirror = git(
            path,
            "config",
            "--bool",
            "--default=false",
            "--get",
            f"remote.{remote}.mirror",
        )
        require(mirror == "false", "mirror-remote")
    return hashlib.sha256(json.dumps(scope).encode()).hexdigest()


def apply(action, report, message):
    path = Path(report["path"])
    head = report["revision"]
    branch = report["branch"]
    require(
        git(path, "symbolic-ref", "HEAD") == f"refs/heads/{branch}"
        and git(path, "rev-parse", "HEAD") == head,
        "checkout-changed",
    )
    if action == "commit":
        # Read the reviewed message from memory. Never stage the whole checkout.
        require(git(path, "write-tree") == report["tree"], "index-changed")
        result = subprocess.run(
            ["git", "commit", "--quiet", "-F", "-"],
            cwd=path,
            input=message,
            text=True,
            stdout=sys.stderr,
            check=False,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        require(not result.returncode, "commit-failed")
        require(
            git(path, "show", "-s", "--format=%P %T", "HEAD")
            == f"{head} {report['tree']}",
            "unexpected-commit",
        )
    else:
        remote = report["remote"]
        ref = f"refs/heads/{branch}"
        git(
            path,
            "push",
            "--no-follow-tags",
            "--recurse-submodules=no",
            "--",
            remote,
            f"{head}:{ref}",
            error="push-failed",
        )
        require(remote_heads(path, remote, ref).get(ref) == head, "push-unverified")
        if not report["remote_revision"]:
            git(
                path,
                "branch",
                f"--set-upstream-to=refs/remotes/{remote}/{branch}",
                "--",
                branch,
                error="pushed-but-tracking-failed",
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("status", "commit", "push"))
    parser.add_argument("--feature", required=True)
    parser.add_argument("--base")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--central", action="store_true")
    target.add_argument("--member")
    parser.add_argument("--message-file", type=Path)
    parser.add_argument("--approved")
    args = parser.parse_args()
    validate_branch(args.feature)
    rows = workspace_checkouts()
    bases = base_names(rows, args.base)
    pairs = list(zip(rows, bases, strict=True))
    if args.action == "status":
        if args.member or args.central or args.approved or args.message_file:
            parser.error("Status takes only --feature and an optional --base.")
        reports = [inspect(row, base, args.feature) for row, base in pairs]
        print(json.dumps(dict(repositories=reports)))
        return int(any(r["issues"] for r in reports))

    if bool(args.message_file) != (args.action == "commit"):
        parser.error("commit requires --message-file. Omit it for other actions.")
    selected = [
        (r, b)
        for r, b in pairs
        if (r is rows[0] and args.central) or args.member in r.members
    ]
    require(len(selected) == 1, "Select one checkout with --central or --member.")
    row, base = selected[0]
    report = inspect(row, base, args.feature)
    require(not report["issues"], ", ".join(report["issues"]))
    message = args.message_file.read_text() if args.message_file else ""
    approval = proposal(args.action, report, message)
    if args.approved is None:
        print(json.dumps(dict(report, action=args.action, approval=approval)))
        return 0
    require(args.approved == approval, "stale approval")
    apply(args.action, report, message)
    updated = inspect(row, base, args.feature)
    print(json.dumps(updated))
    return int(bool(updated["issues"]))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        sys.exit(main())
    except (
        GitError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ImportError,
        yaml.YAMLError,
    ) as exc:
        sys.exit(f"Crossrepo review stopped: {exc}")
