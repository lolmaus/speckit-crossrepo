"""Check the upstream dependency without importing the installed step."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SPECIFY = Path(".specify")
WORKFLOWS = SPECIFY / "workflows"


def check_hooks():
    config = SPECIFY / "extensions.yml"
    if not config.exists():
        return
    settings = yaml.safe_load(config.read_text()) or {}
    for hook in settings.get("hooks", {}).get("after_tasks", []):
        if (
            hook.get("command") == "speckit.multirepo.tasks"
            and hook.get("enabled") is not False
        ):
            raise ValueError(
                "The active speckit.multirepo.tasks hook rewrites the central checklist. "
                "Resolve the conflict in .specify/extensions.yml before continuing."
            )


def check_command(extension: str, command: str):
    registry = json.loads((SPECIFY / "extensions/.registry").read_text())
    entry = registry["extensions"].get(extension, {})
    commands = entry.get("registered_commands", {})
    if not entry.get("enabled") or not any(
        command in group for group in commands.values()
    ):
        raise ValueError(f"No enabled registration for {command}.")


def check_install(files: dict[str, str]):
    problems = []
    for name, expected in files.items():
        path = WORKFLOWS / name
        if not path.is_file():
            problems.append(f"Missing {path}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            problems.append(f"Unexpected contents in {path}")
    if problems:
        raise ValueError("\n".join(problems))
    steps = json.loads((WORKFLOWS / "steps/step-registry.json").read_text())["steps"]
    workflows = json.loads((WORKFLOWS / "workflow-registry.json").read_text())[
        "workflows"
    ]
    if "multirepo-implement" not in steps:
        raise ValueError("The multirepo-implement step is not registered.")
    for name in files:
        if name.endswith("/workflow.yml") and Path(name).parent.name not in workflows:
            raise ValueError(f"Unregistered workflow: {name}")


def check_central() -> str:
    check_hooks()
    lock = json.loads((ROOT / "upstream.json").read_text())
    check_command("crossrepo", "speckit.crossrepo.check")
    check_command("crossrepo", "speckit.crossrepo.prepare")
    check_command("crossrepo", "speckit.crossrepo.impact")
    check_command("crossrepo", "speckit.crossrepo.iterate")
    check_command("crossrepo", "speckit.crossrepo.before-converge")
    check_command("crossrepo", "speckit.crossrepo.after-converge")
    check_command("crossrepo", "speckit.crossrepo.review")
    check_command("crossrepo", "speckit.crossrepo.release")
    check_command("crossrepo", "speckit.crossrepo.finish")
    check_command("crossrepo", "speckit.crossrepo.handoff")
    check_command("crossrepo", "speckit.crossrepo.pickup")
    flow = "crossrepo/workflow.yml"
    expected = hashlib.sha256((ROOT / "workflow" / flow).read_bytes()).hexdigest()
    check_install({**lock["files"], flow: expected})
    return lock["commit"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before-install", choices=("central", "member"))
    parser.add_argument("--member", action="store_true")
    args = parser.parse_args()
    if args.member:
        check_command("multirepo", "speckit.multirepo.implement")
        return
    if args.before_install:
        if args.before_install == "central":
            check_hooks()
        print(json.loads((ROOT / "upstream.json").read_text())["commit"])
        return
    print(f"Crossrepo dependencies match speckit-multirepo {check_central()}.")


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        yaml.YAMLError,
    ) as exc:
        sys.exit(f"Crossrepo check failed: {exc}")
