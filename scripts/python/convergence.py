"""Verify the complete feature before and after the native convergence review."""

import argparse
import hashlib
import importlib
import json
import sys
from pathlib import Path

import yaml

import check
from iterate import checklist, member_document, read, require, workflow


def check_hooks():
    hooks = yaml.safe_load(read(check.SPECIFY / "extensions.yml"))["hooks"]
    for stage in ("before", "after"):
        event = f"{stage}_converge"
        matches = [
            hook
            for hook in hooks.get(event, [])
            if hook.get("command") == f"speckit.crossrepo.{stage}-converge"
            and hook.get("enabled", True)
        ]
        require(
            len(matches) == 1
            and matches[0].get("optional") is False
            and not matches[0].get("condition"),
            f"Expected one mandatory Crossrepo hook for {event}.",
        )


def completed(step, path, text):
    tasks = checklist(step, text)
    pending = [key for key, task in tasks.items() if not task.done]
    require(not pending, f"Open tasks in {path}: {', '.join(pending)}")
    return tasks


def review_inputs(step, feature, names):
    """Bind the two hooks to the same artifacts, assignments and checks."""
    check_hooks()
    workspace = step.workspace.load_workspace(Path.cwd())
    paths = {m.id: (feature / m.tasks_file).resolve() for m in workspace.members}
    artifacts = {
        file: read(feature / file) for file in ("spec.md", "plan.md", "tasks.md")
    }
    tasks = completed(step, feature / "tasks.md", artifacts["tasks.md"])
    require(tasks, "Expected a complete central checklist.")
    require(
        len(set(names)) == len(names) and set(names) <= paths.keys(),
        "Unknown or duplicate member in the review.",
    )
    documents = {}
    assigned = set()
    for member in workspace.members:
        name = member.id
        if name not in names:
            require(not paths[name].exists(), f"Include {name} in the review.")
            continue
        text, _ = member_document(step, feature, member, paths)
        documents[name] = text
        for key, task in completed(step, paths[name], text).items():
            require(
                key in tasks and key not in assigned and task.text == tasks[key].text,
                f"Check assignment {key} in {paths[name]}.",
            )
            assigned.add(key)
    require(assigned, "No completed member assignments to review.")
    inputs = [str(feature), read(check.SPECIFY / "workspace.yml"), artifacts, documents]
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def converged_review(review):
    """Distinguish a successful post-hook from the pre-hook's input snapshot."""
    return hashlib.sha256(f"converged:{review}".encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    stages = parser.add_subparsers(dest="stage", required=True)
    before = stages.add_parser("before", allow_abbrev=False)
    after = stages.add_parser("after", allow_abbrev=False)
    for command in (before, after):
        command.add_argument("--feature", required=True, type=Path)
        command.add_argument("--members", nargs="+", required=True)
    after.add_argument("--review", required=True)
    after.add_argument(
        "--outcome", choices=("converged", "tasks_appended"), required=True
    )
    args = parser.parse_args()
    check.check_central()
    sys.path.insert(0, str(check.WORKFLOWS / "steps"))
    step = importlib.import_module("multirepo-implement")
    feature = args.feature.resolve()
    require(
        feature.is_relative_to(Path.cwd()), "Use a feature in the central checkout."
    )
    review = review_inputs(step, feature, args.members)
    if args.stage == "after":
        require(args.outcome == "converged", "tasks_appended requires another review.")
        require(args.review == review, "Inputs changed. Repeat the convergence review.")
    result = workflow(feature, args.members)
    require(
        review == review_inputs(step, feature, args.members),
        "Review inputs changed during verification.",
    )
    print(
        json.dumps(
            dict(
                review=converged_review(review) if args.stage == "after" else review,
                converged=args.stage == "after",
                verification=result["verification"],
            )
        )
    )


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        main()
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ImportError,
        yaml.YAMLError,
    ) as exc:
        sys.exit(f"Release blocked: {exc}")
