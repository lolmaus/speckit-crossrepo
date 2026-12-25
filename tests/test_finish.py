"""Verify member and central merges against disposable Git targets."""

import json

import yaml
from test_prepare import CONFIG, FEATURE_BRANCH, commit, git, prepare, publish, snapshot

from scripts.dev.workspace import FEATURE, run, workspace

SCRIPT = ".specify/extensions/crossrepo/scripts/python/finish.py"
MEMBERS = ("lib", "installed", "front", "back")


def delivery(root):
    central, feature = workspace(root, "lib", "front", "back", "other")
    config = central / ".specify/workspace.yml"
    data = yaml.safe_load(config.read_text())
    data["members"].append({"id": "installed", "path": "../lib"})
    config.write_text(yaml.safe_dump(data))
    (central / CONFIG).write_text("base_branch: main\n")
    paths = [central, *(root / name for name in ("lib", "front", "back", "other"))]
    remotes = {path.name: publish(path) for path in paths}
    prepare(central, ok=True)
    (feature / "plan.md").write_text("# Deliver the profile change\n")
    lines = []
    for i, member in enumerate(("lib", "front", "back"), start=1):
        task = f"- [X] T00{i} Update {member}.\n"
        lines.append(task)
        (feature / f"tasks/{member}.md").write_text(
            task + "\n## Verification\n\n- `true`\n"
        )
        path = root / member
        (path / "tracked").write_text(f"Change in {member}")
        commit(path, f"Update {member}")
        git(path, "push", "-qu", "team", FEATURE_BRANCH)
    (feature / "tasks.md").write_text("".join(lines))
    (feature / "tasks/installed.md").write_text("## Verification\n\n- `true`\n")
    return central, feature, remotes


def merge(remote):
    head = git(remote, "rev-parse", FEATURE_BRANCH)
    git(remote, "merge", "--ff-only", FEATURE_BRANCH)
    return head, git(remote, "rev-parse", "HEAD")


def finish(central, *evidence, ok=True):
    output = run(
        central,
        "python3",
        "-B",
        SCRIPT,
        "--feature",
        FEATURE,
        "--branch",
        FEATURE_BRANCH,
        "--members",
        *MEMBERS,
        *evidence,
        ok=ok,
    )
    return json.loads(output) if ok else output


def test_wait_for_both_consumers_then_central(tmp_path):
    central, feature, remotes = delivery(tmp_path)
    evidence = [
        "--merged",
        "lib",
        *merge(remotes["lib"]),
        "--merged",
        "front",
        *merge(remotes["front"]),
    ]
    before = snapshot(central)
    assert "back" in finish(central, *evidence, ok=False)
    assert snapshot(central) == before
    back = git(tmp_path / "back", "rev-parse", "HEAD")
    previous = git(remotes["back"], "rev-parse", "HEAD")
    assert "predates" in finish(
        central, *evidence, "--merged", "back", back, previous, ok=False
    )
    assert "target" in finish(
        central, *evidence, "--merged", "back", back, back, ok=False
    )
    evidence += ["--merged", "back", *merge(remotes["back"])]
    git(remotes["front"], "branch", "-d", FEATURE_BRANCH)
    ready = finish(central, *evidence)
    assert ready["members_merged"] and not ready["complete"]
    assert snapshot(central) == before

    (feature / "spec.md").write_text(
        "# Profile\n\nBoth adapters use the published package.\n"
    )
    commit(central, "Finalize the profile specification")
    git(central, "push", "-qu", "team", FEATURE_BRANCH)
    assert not finish(central, *evidence)["complete"]
    head = git(central, "rev-parse", "HEAD")
    assert not finish(central, *evidence, "--central", head)["complete"]
    assert "target" in finish(central, *evidence, "--central", head, head, ok=False)
    evidence += ["--central", *merge(remotes["central"])]
    git(remotes["central"], "branch", "-d", FEATURE_BRANCH)
    (remotes["central"] / "later").write_text("subsequent change")
    commit(remotes["central"], "Another feature")
    assert finish(central, *evidence)["complete"]
    (feature / "spec.md").write_text("# Not merged\n")
    assert "artifact" in finish(central, *evidence, ok=False)
    assert not (tmp_path / "calls").exists()


def test_squash_merge_and_unreported_work(tmp_path):
    central, feature, remotes = delivery(tmp_path)
    front = remotes["front"]
    head = git(front, "rev-parse", FEATURE_BRANCH)
    git(front, "merge", "--squash", FEATURE_BRANCH)
    commit(front, "Squash frontend commits")
    squash = git(front, "rev-parse", "HEAD")
    assert squash != head
    library = merge(remotes["lib"])
    evidence = [
        "--merged",
        "lib",
        *library,
        "--merged",
        "front",
        head,
        squash,
        "--merged",
        "back",
        *merge(remotes["back"]),
    ]
    assert finish(central, *evidence)["members_merged"]
    assert "Duplicate" in finish(
        central, *evidence, "--merged", "installed", *library, ok=False
    )
    assert "Unknown" in finish(
        central, *evidence, "--merged", "bogus", *library, ok=False
    )
    tasks = feature / "tasks.md"
    original = tasks.read_text()
    tasks.write_text(original + "- [ ] T004 Validate the application.\n")
    assert "T004" in finish(central, *evidence, ok=False)
    tasks.write_text(original)
    other = tmp_path / "other"
    (other / "tracked").write_text("Dependency change without a task file")
    assert "other" in finish(central, *evidence, ok=False)
    commit(other, "Upgrade a dependency")
    assert "other" in finish(central, *evidence, ok=False)
    git(other, "push", "-qu", "team", FEATURE_BRANCH)
    evidence += ["--merged", "other", *merge(remotes["other"])]
    assert finish(central, *evidence)["members_merged"]
    (tmp_path / "front/tracked").write_text("More work")
    commit(tmp_path / "front", "Further changes")
    assert "source" in finish(central, *evidence, ok=False)
    evidence[evidence.index(head)] = git(tmp_path / "front", "rev-parse", "HEAD")
    assert "remote source" in finish(central, *evidence, ok=False)


def test_missing_central_tasks_do_not_count_as_delivered(tmp_path):
    central, feature, remotes = delivery(tmp_path)
    evidence = []
    for name in ("lib", "front", "back"):
        evidence.extend(("--merged", name, *merge(remotes[name])))
    git(central, "add", "--", str(feature / "plan.md"))
    git(
        central,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.org",
        "commit",
        "-qm",
        "Partial central artifacts",
    )
    git(central, "push", "-qu", "team", FEATURE_BRANCH)
    head = git(central, "rev-parse", "HEAD")
    assert "artifact" in finish(central, *evidence, "--central", head, ok=False)
    assert "artifact" in finish(
        central, *evidence, "--central", *merge(remotes["central"]), ok=False
    )
    assert (central / ".claude/skills/speckit-crossrepo-finish/SKILL.md").is_file()
