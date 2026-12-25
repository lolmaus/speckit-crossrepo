"""Assign or verify the next upstream wave of a reviewed task selection."""

import argparse
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

import yaml


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


@dataclass(frozen=True)
class Task:
    line: str
    heading: str

    @property
    def done(self):
        return self.line.split("[", 1)[1][0] != " "

    @property
    def text(self):
        return self.line.split("]", 1)[1].strip()


def checklist(step, text):
    """Keep verbatim Spec Kit lines, excluding upstream's fenced and commented examples."""
    found: dict[str, Task] = {}
    heading = ""
    for line in step.tasks.task_lines(text):
        if line.startswith("## "):
            heading = line
        if not (match := re.match(r"^\s*[-*]\s+\[[ xX]\]\s+(T[0-9]+)\s+\S", line)):
            continue
        key = match[1]
        require(key not in found, f"Duplicate task {key}.")
        found[key] = Task(line, heading)
    require(
        list(found) == [t.id for t in step.tasks.parse_tasks(text)],
        "Expected one Spec Kit ID and description per checkbox.",
    )
    return found


def read(path):
    return path.read_bytes().decode("utf-8")


def close_tasks(root, original, tasks, ids):
    updated = original
    for key in ids:
        line = tasks[key].line
        require(
            updated.splitlines().count(line) == 1, f"Ambiguous source line for {key}."
        )
        updated = re.sub(
            "^" + re.escape(line) + r"(?=\r?$)",
            lambda m: m[0].replace("[ ]", "[X]", 1),
            updated,
            flags=re.MULTILINE,
        )
    require(
        read(root) == original, "The central checklist changed during verification."
    )
    root.write_bytes(updated.encode())


def workflow(feature, names, dispatch="external", phase="all"):
    """Read the actual step result, including failures, from this workflow run."""
    run_id = "iterate-" + uuid.uuid4().hex
    inputs = dict(
        feature=str(feature),
        members=",".join(names),
        dispatch=dispatch,
        phase=phase,
        confirm="approve",
        review="approve",
    )
    args = [arg for key, value in inputs.items() for arg in ("-i", f"{key}={value}")]
    result = subprocess.run(
        ["specify", "workflow", "run", "crossrepo", *args, "--json"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "SPECKIT_WORKFLOW_RUN_ID": run_id},
    )
    path = Path(".specify/workflows/runs") / run_id / "state.json"
    require(path.is_file(), result.stderr or result.stdout or f"Missing {path}")
    state = json.loads(read(path))
    step = state["step_results"].get("implement", {})
    output = step.get("output") or {}
    require(
        not result.returncode and state["status"] == "completed",
        f"{path}: {output.get('verification')} {step.get('error') or state.get('error')}",
    )
    require(
        not output.get("missing") and not output.get("not_ready"),
        f"Missing or held members in {path}",
    )
    require(
        sorted(r["repo"] for r in output["results"]) == sorted(names),
        f"Unexpected member results in {path}",
    )
    if phase == "all":
        require(
            output["verification"] == dict.fromkeys(names, "verified"),
            f"Missing verification evidence in {path}",
        )
    else:
        require(output["waves"] == [names], f"Unexpected dispatch wave in {path}")
    return output


def assignments(feature, wave):
    preview = workflow(feature, wave, phase="bundles")
    rules = {r["repo"]: r["governance"] for r in preview["results"]}
    check = workflow(feature, wave, phase="precheck")
    workers = []
    for row in check["results"]:
        name = row["repo"]
        require(
            rules[name] and Path(rules[name]).is_file(), f"Missing rules for {name}."
        )
        if row["status"] == "skipped":
            require(
                check["verification"].get(name) == "verified",
                f"Unverified skip for {name}.",
            )
            continue
        workers.append(
            dict(
                repo=name,
                cwd=next(m["path"] for m in preview["members"] if m["repo"] == name),
                tasks_file=row["tasks_file"],
                governance=rules[name],
                precheck=row.get("verification"),
            )
        )
    return workers


@dataclass(frozen=True)
class Selection:
    by_member: dict[str, list[str]]
    owners: dict[str, str]
    pending: set[str]
    waves: list[list[str]]
    before_dispatch: list[str]

    @property
    def wave(self):
        return self.waves[0] if self.waves else []


def select(args, step, tasks, workspace):
    members = {m.id: m for m in workspace.members}
    owners: dict[str, str] = {}
    selected = {}
    for name, *ids in args.repo:
        require(
            name in members and ids, f"Unknown member or missing task IDs for {name}."
        )
        require(name not in selected, f"Duplicate member {name}.")
        selected[name] = ids
        for key in ids:
            require(key in tasks, f"Unknown task {key}.")
            require(key not in owners, f"Duplicate assignment {key}.")
            owners[key] = name
    for name in args.check:
        require(
            name in members and name not in selected,
            f"Invalid verification member {name}.",
        )
        selected[name] = []

    order = step.workspace.workspace_waves(workspace, list(selected))
    pending = {key for key in owners if not tasks[key].done}
    waves = [
        [name for name in group if pending.intersection(selected[name])]
        for group in order
    ]
    waves = [group for group in waves if group]
    for wave in waves:
        require(
            len({members[n].path for n in wave}) == len(wave),
            "Do not launch parallel workers in the same checkout.",
        )
    # A verification-only dependency must pass before any worker in this wave
    # can receive a task. Other checks (for example browser tests) can wait.
    required = set(waves[0]) if waves else set()
    for group in reversed(order):
        for name in group:
            if name in required:
                required.update(members[name].depends_on)
    before_dispatch = [name for name in args.check if name in required]
    return Selection(selected, owners, pending, waves, before_dispatch)


def member_document(step, feature, member, paths):
    name = member.id
    reserved = {feature / filename for filename in ("spec.md", "plan.md", "tasks.md")}
    path = paths[name]
    require(
        path.is_relative_to(feature)
        and path.suffix == ".md"
        and path not in reserved
        and list(paths.values()).count(path) == 1,
        f"Unsafe or shared task path for {name}.",
    )
    require(member.path.is_dir(), f"Missing checkout for {name}.")
    require(path.is_file(), f"Prepare {path} with a ## Verification section.")
    text = read(path)
    require(step.tasks.is_marked_ready(text), f"{name} is on hold.")
    commands = step.verification.parse_verification(text)
    require(
        text.count("## Verification") == 1 and commands,
        f"Missing Verification commands in {path}.",
    )
    return text, commands


def prepare(action, step, feature, workspace, tasks, selection):
    """Validate all assignments before writing the first wave to member files."""
    members = {m.id: m for m in workspace.members}
    paths = {m.id: (feature / m.tasks_file).resolve() for m in workspace.members}
    # Upstream ignores edges to unselected members. Omitting a verification
    # dependency can put the producer and consumers in the same wave.
    dependencies = {dep for n in selection.by_member for dep in members[n].depends_on}
    for name in sorted(dependencies - selection.by_member.keys()):
        path = paths[name]
        if path.is_relative_to(feature) and path.is_file():
            text = read(path)
            require(
                step.tasks.has_task_checkboxes(text)
                or step.verification.parse_verification(text) is None,
                f"Include the prerequisite with --check {name}.",
            )
    documents = {}
    updates = {}
    scope = {}
    for name, ids in selection.by_member.items():
        member = members[name]
        path = paths[name]
        text, commands = member_document(step, feature, member, paths)
        documents[name] = text
        existing = checklist(step, text)
        require(ids or not existing, f"{name} must be verification-only.")
        for key, item in existing.items():
            require(
                key in tasks and item.text == tasks[key].text,
                f"Changed assignment {key} in {path}.",
            )
            require(
                selection.owners.get(key, name) == name
                and (key in ids or tasks[key].done),
                f"Unexpected assignment {key} in {path}.",
            )
            require(
                item.done or key in selection.pending,
                f"Unexpected open task {key} in {path}.",
            )
        additions = []
        heading = next(reversed(existing.values())).heading if existing else None
        for key, task in tasks.items():
            if key not in ids or key in existing:
                continue
            require(not task.done, f"Missing completed assignment {key} in {path}.")
            if name in selection.wave:
                require(action != "verify", f"Start {key} before verification.")
                if task.heading and task.heading != heading:
                    heading = task.heading
                    additions.append(heading)
                additions.append(task.line)
        if additions:
            content = "\n\n".join(additions) + "\n\n"
            updates[name] = text.replace(
                "## Verification", content + "## Verification", 1
            )
        scope[name] = dict(
            path=str(member.path),
            tasks_file=member.tasks_file,
            depends_on=member.depends_on,
            tasks=[
                dict(heading=tasks[key].heading, text=tasks[key].text) for key in ids
            ],
            checks=[
                dict(name=c.name, command=c.command, expected_exit=c.expected_exit)
                for c in commands
            ],
        )
    return paths, documents, updates, scope


def iterate(args, step):
    feature = Path(args.feature).resolve()
    require(
        feature.is_relative_to(Path.cwd()), "Use a feature inside the central checkout."
    )
    root = feature / "tasks.md"
    require(not root.is_symlink(), "Use a regular central checklist.")
    original = read(root)
    tasks = checklist(step, original)
    workspace = step.workspace.load_workspace(Path.cwd())
    selection = select(args, step, tasks, workspace)
    wave = selection.wave
    paths, documents, updates, scope = prepare(
        args.action, step, feature, workspace, tasks, selection
    )

    # Keep the reviewed assignments and checks stable across progress and retries.
    signature = json.dumps([str(feature), scope], sort_keys=True).encode()
    approval = hashlib.sha256(signature).hexdigest()
    result = dict(
        feature=str(feature),
        wave=wave,
        before_dispatch=selection.before_dispatch,
        approval=approval,
        complete=not wave,
    )
    if args.action == "preview":
        return dict(result, selection=scope, waves=selection.waves)
    if not wave:
        return result
    require(
        args.approved == approval,
        "Missing or stale approval. Review the preview before proceeding.",
    )
    if selection.before_dispatch and args.action in ("start", "cli"):
        workflow(feature, selection.before_dispatch)
    for name, content in updates.items():
        paths[name].write_bytes(content.encode())
    if args.action == "start":
        return dict(result, workers=assignments(feature, wave))

    reached = [
        n
        for n, ids in selection.by_member.items()
        if ids and (n in wave or not selection.pending.intersection(ids))
    ]
    reached.extend(
        args.check if len(selection.waves) == 1 else selection.before_dispatch
    )
    if args.action == "cli":
        output = workflow(feature, wave, dispatch="cli")
    if args.action != "cli" or set(reached) != set(wave):
        output = workflow(feature, reached)
    closed = [
        key
        for key in tasks
        if key in selection.pending and selection.owners[key] in wave
    ]
    marks = re.compile(r"(?m)^([ \t]*[-*][ \t]+)\[[Xx]\]")
    for name in reached:
        expected = updates.get(name, documents[name])
        current = read(paths[name])
        require(
            marks.sub(r"\1[ ]", current) == marks.sub(r"\1[ ]", expected),
            f"Assignment or checks changed in {paths[name]}.",
        )
        require(not step.tasks.open_task_ids(current), f"Open assignments for {name}.")
    close_tasks(root, original, tasks, closed)
    result.update(
        closed=closed,
        complete=len(selection.waves) == 1,
        verification=output["verification"],
    )
    return result


def main():
    import check

    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("preview", "start", "verify", "cli"))
    parser.add_argument("--feature", required=True)
    parser.add_argument("--repo", nargs="+", action="append", required=True)
    parser.add_argument("--check", action="append", default=[])
    parser.add_argument("--approved")
    args = parser.parse_args()
    check.check_central()
    sys.path.insert(0, str(check.WORKFLOWS / "steps"))
    step = importlib.import_module("multirepo-implement")
    print(json.dumps(iterate(args, step)))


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
        sys.exit(f"Crossrepo iteration stopped: {exc}")
