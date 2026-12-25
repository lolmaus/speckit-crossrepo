"""Check publication and consumer installs without running release or upgrade commands."""

import argparse
import hashlib
import importlib
import json
import os
import sys
from pathlib import Path

import yaml

import check
from convergence import converged_review, review_inputs
from iterate import require
from prepare import GitError, git


def check_tag(path, remote, tag, commit):
    require(remote in git(path, "remote").splitlines(), "Unknown release remote.")
    ref = f"refs/tags/{tag}"
    git(path, "check-ref-format", ref, error="Invalid release tag.")
    # An annotated tag's own object ID differs from the commit it names.
    peeled = ref + "^{}"
    listing = git(
        path,
        "ls-remote",
        "--tags",
        "--",
        remote,
        ref,
        peeled,
        error="Cannot read remote tags.",
    )
    refs = dict(line.split("\t")[::-1] for line in listing.splitlines())
    require(ref in refs, f"Missing remote tag {tag}.")
    require(
        refs.get(peeled, refs[ref]) == commit,
        f"Remote tag {tag} points to a different commit.",
    )


def run_check(step, feature, path, name, command):
    log = feature / "verification" / f"release-{name}.log"
    require(log.resolve().is_relative_to(feature), "Unsafe log path.")
    outcome = step.verification.run_verification(
        [step.verification.VerificationCommand(name, command)],
        cwd=path,
        timeout=3600,
        log_path=log,
        attempt=1,
        label="release",
    )
    require(outcome["status"] == "verified", f"Check failed for {name}. See {log}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("stage", choices=("available", "verify"))
    parser.add_argument("--feature", required=True, type=Path)
    parser.add_argument("--members", nargs="+", required=True)
    parser.add_argument("--review", required=True)
    parser.add_argument("--producer", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--registry-check", required=True)
    parser.add_argument(
        "--consumer", nargs=2, action="append", metavar=("ID", "CHECK"), default=[]
    )
    parser.add_argument("--central-check")
    parser.add_argument("--remote")
    parser.add_argument("--tag")
    parser.add_argument("--commit")
    parser.add_argument("--release")
    args = parser.parse_args()
    require(
        bool(args.release) == (args.stage == "verify"),
        "Pass --release only for verify.",
    )
    require(
        args.package.strip() and args.version.strip(),
        "Specify the package and exact version.",
    )
    tag = (args.remote, args.tag, args.commit)
    require(
        all(tag) or all(x is None for x in tag),
        "Supply --remote, --tag and --commit together.",
    )
    check.check_central()
    sys.path.insert(0, str(check.WORKFLOWS / "steps"))
    step = importlib.import_module("multirepo-implement")
    feature = args.feature.resolve()
    require(
        feature.is_relative_to(Path.cwd()), "Use a feature in the central checkout."
    )

    def check_review():
        review = review_inputs(step, feature, args.members)
        require(
            converged_review(review) == args.review,
            "Check the convergence result and reviewed inputs.",
        )

    check_review()
    workspace = step.workspace.load_workspace(Path.cwd())
    paths = {m.id: m.path for m in workspace.members}
    require(args.producer in args.members, "Include the producer in convergence.")
    producer = paths[args.producer]
    checks = dict(args.consumer)
    require(len(checks) == len(args.consumer), "Duplicate consumer.")
    require(checks or args.central_check, "Include the consuming checkouts.")
    require(
        checks.keys() <= paths.keys() and args.producer not in checks,
        "Invalid consumer.",
    )
    consumers = [(name, paths[name], command) for name, command in checks.items()]
    if args.central_check is not None:
        consumers.append(("central checkout", Path.cwd(), args.central_check))
    for name, path, command in consumers:
        require(
            path.is_dir() and command.strip(), f"Missing checkout or check for {name}."
        )

    scope = [
        args.review,
        args.producer,
        args.package,
        args.version,
        tag,
        args.registry_check,
        args.consumer,
        args.central_check,
    ]
    release = hashlib.sha256(json.dumps(scope).encode()).hexdigest()
    if args.stage == "verify":
        require(
            release == args.release,
            "Release or checks changed. Check availability again.",
        )

    os.environ.update(
        CROSSREPO_PACKAGE=args.package,
        CROSSREPO_VERSION=args.version,
        SPECIFY_FEATURE_DIRECTORY=str(feature),
    )
    if args.tag:
        check_tag(producer, *tag)
    run_check(step, feature, producer, "registry", args.registry_check)
    if args.stage == "verify":
        for name, path, command in consumers:
            run_check(step, feature, path, name, command)
    check_review()
    print(
        json.dumps(
            dict(
                package=args.package,
                version=args.version,
                release=release,
                consumers=[name for name, _, _ in consumers],
                verified=args.stage == "verify",
            )
        )
    )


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
        sys.exit(f"Delivery blocked: {exc}")
