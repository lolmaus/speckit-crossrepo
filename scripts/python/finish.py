"""Check host-reported merge revisions against the workspace's live Git targets."""

import argparse
import importlib
import json
import re
import sys
from pathlib import Path

import yaml

import check
from convergence import review_inputs
from prepare import (
    GitError,
    base_names,
    compare_tips,
    git,
    validate_branch,
    workspace_checkouts,
)
from review import inspect, require


def check_checkout(row, base, branch, evidence, *, central=False):
    """Allow a deleted source branch only after the host confirms the merge."""
    report = inspect(row, base, branch)
    path = Path(row.path)
    merged = len(evidence) == 2
    if merged and report["issues"] == ["missing-upstream"]:
        compare_tips(
            path, report["remote"], report["revision"], report["base_revision"]
        )
    else:
        require(not report["issues"], ", ".join(report["issues"]))

    if not central:
        require(not report["changes"], "Review the uncommitted changes.")
    head = report["revision"]
    if not evidence:
        if not central:
            require(
                report["remote_revision"] is None
                and head == git(path, "rev-parse", f"refs/heads/{base}"),
                "Missing merge evidence.",
            )
        return

    require(head == evidence[0], "The local source revision differs from the review.")
    require(
        report["remote_revision"] in (None, head),
        "The remote source revision differs from the review.",
    )
    if not merged:
        require(report["remote_revision"] == head, "Push the central revision first.")
        return

    revision = evidence[1]
    require(
        re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision),
        "Expected a full merge revision.",
    )
    git(
        path,
        "merge-base",
        "--is-ancestor",
        revision,
        report["base_revision"],
        error=f"Cannot confirm the merge on target {report['target']}.",
    )
    # A squash need not descend from the source, but it cannot predate it.
    require(
        revision == head or git(path, "merge-base", revision, head) != revision,
        "The reported merge predates the source revision.",
    )


def check_artifacts(feature, workspace, members, evidence):
    """Confirm that the pushed and merged feature includes the reviewed files."""
    root = Path.cwd()
    files = [feature / name for name in ("spec.md", "plan.md", "tasks.md")]
    files.extend(feature / m.tasks_file for m in workspace.members if m.id in members)
    paths = [str(file.relative_to(root)) for file in files]
    git(
        root,
        "--literal-pathspecs",
        "ls-files",
        "--error-unmatch",
        "--",
        *paths,
        error="Missing central artifacts in Git.",
    )
    git(
        root,
        "--literal-pathspecs",
        "diff",
        "--quiet",
        evidence[0],
        "--",
        str(feature.relative_to(root)),
        error="Uncommitted feature artifact changes.",
    )
    if len(evidence) == 2:
        git(
            root,
            "--literal-pathspecs",
            "diff",
            "--quiet",
            *evidence,
            "--",
            str(feature.relative_to(root)),
            error="The merged feature artifacts differ from the review.",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--feature", type=Path, required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--base")
    parser.add_argument("--members", nargs="+", required=True)
    parser.add_argument(
        "--merged",
        nargs=3,
        action="append",
        default=[],
        metavar=("ID", "HEAD", "MERGE"),
    )
    parser.add_argument("--central", nargs="+", default=[], metavar="REVISION")
    args = parser.parse_args()
    require(
        len(args.central) <= 2,
        "Pass the central head and optionally its merge revision.",
    )
    validate_branch(args.branch)
    rows = workspace_checkouts()
    bases = base_names(rows, args.base)
    sys.path.insert(0, str(check.WORKFLOWS / "steps"))
    step = importlib.import_module("multirepo-implement")
    feature = args.feature.resolve()
    require(
        feature.is_relative_to(Path.cwd()), "Use a feature in the central checkout."
    )
    review_inputs(step, feature, args.members)
    workspace = step.workspace.load_workspace(Path.cwd())

    paths = {name: row.path for row in rows[1:] for name in row.members}
    merges = {}
    for name, head, revision in args.merged:
        require(name in paths, f"Unknown member checkout for {name}.")
        require(paths[name] not in merges, f"Duplicate merge for {name}.")
        merges[paths[name]] = [head, revision]

    for row, base in zip(rows, bases, strict=True):
        central = row is rows[0]
        evidence = args.central if central else merges.get(row.path, [])
        try:
            check_checkout(row, base, args.branch, evidence, central=central)
        except GitError as exc:
            owner = "central" if central else ", ".join(row.members)
            raise GitError(f"{owner}: {exc}") from exc
    if args.central:
        check_artifacts(feature, workspace, args.members, args.central)
    print(json.dumps(dict(members_merged=True, complete=len(args.central) == 2)))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        main()
    except (
        GitError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ImportError,
        yaml.YAMLError,
    ) as exc:
        sys.exit(f"Feature open: {exc}")
