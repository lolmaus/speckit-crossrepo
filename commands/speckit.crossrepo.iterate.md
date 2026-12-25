---
description: Assign and verify one approved increment from the central checklist.
scripts:
  sh: .specify/scripts/bash/check-prerequisites.sh --json --require-spec --require-tasks --include-tasks
  ps: .specify/scripts/powershell/check-prerequisites.ps1 -Json -RequireSpec -RequireTasks -IncludeTasks
  py: .specify/scripts/python/check_prerequisites.py --json --require-spec --require-tasks --include-tasks
---

# Implement one increment

Run `{SCRIPT}` in the central repository. Stop on failure.

## User input

```text
$ARGUMENTS
```

## Choose the work

Read `spec.md`, `plan.md`, and the complete `tasks.md` in the returned `FEATURE_DIR`. Read the central and member instructions. Use the developer's requested increment and the plan's ownership, order, and checks.

1. Select the smallest independently testable group of task IDs. Keep later work in the central checklist. Resolve earlier prerequisites first. Keep central work with the coordinator. Ask about ambiguous ownership or scope before assigning anything.
2. Present the implementation plan for review. Check the current branches and run `git status --porcelain` in every checkout. Allow only known feature changes. Pause for a decision on unrelated work or unexpected branches. Repeat this check before the first code edit and after an interruption.
3. For each selected member, use its `tasks_file` in `.specify/workspace.yml`, defaulting to `tasks/<id>.md` under the feature. Preserve existing assignments, holds, and checks. For a new file, add the member ID, shared context, paths to applicable instructions and skills, and one `## Verification` section. Leave checkbox assignment to the script.
4. Check that the commands under that heading cover the selected work. Append any missing noninteractive checks as bullets in the form ``- test: `npm test` ``. The workflow runs each check in the member root. Derive the commands from project tooling. Stop if checks are unknown. Use a separate verification-only member for final cross-repository checks where the plan requires one.
5. Preview the selection with the installed helper. Replace the example paths, member IDs, and task IDs. Include all selected owners throughout the increment, including those already verified.

```bash
python3 .specify/extensions/crossrepo/scripts/python/iterate.py preview --feature specs/001-demo --repo lib T001 --repo front T002 --repo back T003
```

Add `--check <id>` for each verification-only member. Review the selected tasks, checks, and dependency waves. The returned `approval` identifies this selection. It grants no permission.

The helper supplies `approve` to both local workflow gates. Before proceeding, confirm that the developer authorized dispatch, verification, and automatic acceptance of the local report. Stop at the preview if the project requires a person to accept that report after each run.

Keep the approved selection and value in session context. Reuse approval for unchanged work across retries. If scope changes, review the difference and obtain any additional authorization the project requires.

## Run one wave at a time

Repeat the following steps until `complete` is true. Stop there even if the checklist contains other work.

1. Before a consumer wave, refresh the producer's local build in every importing consumer. Use the project's instructions and verify the installed copies. Stop on any stale copy. Keep the local build through convergence.
2. Repeat the preview command with `start` in place of `preview`. Append `--approved <value>` using the reviewed value.
3. Follow upstream's external dispatch procedure. Launch a separate host subagent for each returned worker. Run independent assignments in the same wave in parallel. Give each worker only its checkout, feature path, task file, governance bundle, relevant instructions, and any failed precheck details. Set `SPECIFY_FEATURE_DIRECTORY` to the absolute feature path and `SPECIFY_FEATURE_NO_PERSIST=1` for worker commands.
4. Have each worker follow its installed `speckit-multirepo-implement` instructions noninteractively with `tasks_file` and `governance` as arguments. Limit edits to its checkout and its assigned checkbox marks. Forbid changes to checks, the central checklist, and other members. Require a report of contract problems. Never dispatch a worker the helper omitted.
5. Wait for all workers. Repeat the same command with `verify` in place of `start`, even if a worker reports failure or the worker list is empty. The helper checks the current wave and previously verified members in the selection. It updates the central checklist only on success. Report the closed IDs and remaining work.

If the developer selected headless CLI workers, replace steps 2 through 5 with one `cli` call using the same arguments. Never switch modes after a failure without checking the effects of the previous run.

## Recover from failure

Inspect the reported workflow state, member logs under `verification/`, and working trees. Preserve completed tasks, checked member assignments, and applicable approvals. Do not mark the central tasks by hand or weaken checks.

- For a producer defect, add a focused corrective task with a fresh ID to the same increment in the central checklist. Include it in the producer's `--repo` group. Preview the revised selection and run the producer first. Refresh every consumer again. The upstream precheck skips completed workers whose checks now pass.
- For a member defect, give the responsible worker its failed check details and the corrective task. Keep unrelated assignments intact.
- For a failed tool or interrupted run, verify the local effects first. Resume with `start` for the same selection. If the cause remains unclear, the fix exceeds approval, or a retry fails, stop and report the evidence.

Report pending manual or browser checks separately. If the application is unavailable, ask the developer to validate the outstanding cases. A verified increment does not establish convergence. Do not commit, push, publish, or open reviews as part of this command.
