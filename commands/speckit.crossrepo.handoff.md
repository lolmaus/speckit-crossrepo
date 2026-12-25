---
description: Transfer work to another session without changing delivery branches.
---

# Hand off a feature

Run from the central repository. Stop all workers. Use the prepared branch name and the current session ID. Generate a new UUID once for this session if it has no ID. Never reuse another session's ID.

## User input

```text
$ARGUMENTS
```

## Prepare the note

Read the feature files, workspace, project instructions, and review status. Write a Markdown note outside the checkouts. Include the following details.

- Affected repositories, local dependency overrides, build commands, and how to verify each install.
- Completed and open task IDs, decisions and reasons, failed approaches, blockers, and the next action.
- Validation results and outstanding checks, including manual checks.
- Review links, approvals and their scope, merges, and package publication status.

Keep credentials, private logs, machine paths, and member commit hashes out of the note.

## Preview and send

Run the helper with the actual feature, branch, note, and session ID. Repeat the setup `--base` override if applicable.

```bash
python3 -B .specify/extensions/crossrepo/scripts/python/handoff.py handoff \
	--branch feat/123/new-widget --session "$SESSION" --feature specs/001-demo \
	--note "$NOTE" --include-central specs/001-demo/tasks.md --include front src/widget.ts
```

Inspect the unpushed commits and both diffs in every checkout. All tracked changes transfer. Repeat `--include-central PATH` or `--include MEMBER PATH` for each new feature file. Use paths relative to the Git checkout. Inspect the preview for omissions. Stop on unrelated tracked edits, secrets, or unresolved operations. Exclude transient files. Never force-add ignored files.

Follow project approval rules for the proposed files, temporary commits, and pushes. Repeat the same command with `--approved` and its preview value. On failure, inspect the remote record and snapshot branches before retrying. Report partial transfers. Never force push, publish packages, or open delivery reviews.

Once the remote record is available, give the developer the feature branch, central handoff branch, and next action. Stop working on the feature. Even this session must use `speckit-crossrepo-pickup` before resuming.
