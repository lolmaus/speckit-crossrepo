---
description: Assign and verify one approved increment from the central checklist.
scripts:
  sh: .specify/scripts/bash/check-prerequisites.sh --json --require-spec --require-tasks --include-tasks
  ps: .specify/scripts/powershell/check-prerequisites.ps1 -Json -RequireSpec -RequireTasks -IncludeTasks
  py: .specify/scripts/python/check_prerequisites.py --json --require-spec --require-tasks --include-tasks
---

# Implement one increment

Before working on a prepared feature, run `python3 -B .specify/extensions/crossrepo/scripts/python/handoff.py guard --branch "$BRANCH" --session "$SESSION"`. Use the feature branch and repeat any setup `--base` override. Use this session's UUID or generate one once. Never copy a claim ID from another session. On failure, stop and report the ownership or access issue.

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
4. Include the project's type checks and tests under that heading. Append missing noninteractive checks as bullets in the form ``- test: `npm test` ``. The workflow runs each check in the member root. Stop if checks are unknown. For shared packages or visible changes, follow [Plan validation](#plan-validation).
5. Preview the selection with the installed helper. Replace the example paths, member IDs, and task IDs. Include all selected owners throughout the increment, including those already verified.

```bash
python3 .specify/extensions/crossrepo/scripts/python/iterate.py preview --feature specs/001-demo --repo lib T001 --repo front T002 --repo back T003 --check installed
```

Add `--check <id>` for each verification-only member. Review the selected tasks, checks, and dependency waves. The returned `approval` identifies this selection. It grants no permission.

The helper supplies `approve` to both local workflow gates. Before proceeding, confirm that the developer authorized dispatch, verification, and automatic acceptance of the local report. Stop at the preview if the project requires a person to accept that report after each run.

Keep the approved selection and value in session context. Reuse approval for unchanged work across retries. If scope changes, review the difference and obtain any additional authorization the project requires.

## Plan validation

- For a local package, use a verification-only member such as `installed`. It must depend on the producer. Each importing worker must depend on that check. Confirm these dependencies in the workspace before dispatch. If setup is missing, propose the required changes for review.
- In the check's task file, use one named command per importing consumer. Include consumers without code changes. Compare the resolved local build with the intended output. Check file contents or a build digest because two builds can share a version. Keep install commands separate from checks.
- Put automated browser checks in a separate verification-only member that depends on the applications under test. Include it with `--check`. Leave verification-only files free of checkboxes.
- For a manual browser check, keep an open task in the central checklist. Exclude it from worker assignments. Record the steps and expected results in the feature.

## Run one wave at a time

Repeat the following steps until `complete` is true. Then [validate the application](#validate-the-application). Leave later increments untouched.

1. After each producer change, run the project's build and local refresh commands in their specified directories. Refresh every importing consumer, even if its worker finished earlier. Restart processes that cache the old build. Keep the local build through convergence. Before dispatching workers that import the package, repeat the preview and confirm that `before_dispatch` lists the install check.
2. Repeat the preview command with `start` in place of `preview`. Append `--approved <value>` using the reviewed value.
3. Follow upstream's external dispatch procedure. Launch a separate host subagent for each returned worker. Run independent assignments in the same wave in parallel. Give each worker only its checkout, feature path, task file, governance bundle, relevant instructions, and any failed precheck details. Set `SPECIFY_FEATURE_DIRECTORY` to the absolute feature path and `SPECIFY_FEATURE_NO_PERSIST=1` for worker commands.
4. Have each worker follow its installed `speckit-multirepo-implement` instructions noninteractively with `tasks_file` and `governance` as arguments. Limit edits to its checkout and its assigned checkbox marks. Forbid changes to checks, the central checklist, and other members. Require a report of contract problems. Never dispatch a worker the helper omitted.
5. Wait for all workers. Repeat the same command with `verify` in place of `start`, even if a worker reports failure or the worker list is empty. The helper checks the current wave and previously verified members in the selection. It updates the central checklist only on success. Report the closed IDs and remaining work.

If the developer selected headless CLI workers, replace steps 2 through 5 with one `cli` call using the same arguments. Never switch modes after a failure without checking the effects of the previous run.

## Validate the application

Inspect the feature's `verification/report.md` and member logs. Require the expected checks to pass. If a local copy is missing or stale, inspect the install log, correct the refresh, and repeat the same approved operation.

Run the planned browser cases after each increment and correction. For automated checks, inspect the browser results from the workflow. For manual checks, record the inputs, expected and actual results, and build evidence in the central task. Close that task only after observing success or receiving the developer's confirmation. If the application is unavailable, keep the task open and ask the developer to run the outstanding cases. Report validation as pending.

## Recover from failure

Inspect the reported workflow state, member logs under `verification/`, and working trees. Preserve completed tasks, checked member assignments, and applicable approvals. Do not mark worker tasks by hand or weaken checks.

- For a producer defect, add a focused corrective task with a fresh ID to the same increment in the central checklist. Include it in the producer's `--repo` group. Preview the revised selection and run the producer first. Refresh every consumer again. The upstream precheck skips completed workers whose checks now pass.
- For a member defect, give the responsible worker its failed check details and the corrective task. Keep unrelated assignments intact.
- For a failed tool or interrupted run, verify the local effects first. Resume with `start` for the same selection. If the cause remains unclear, the fix exceeds approval, or a retry fails, stop and report the evidence.

Report pending checks separately. At a verified milestone, suggest a focused commit through `speckit-crossrepo-review`. Do not commit, push, publish, or open reviews as part of this command.

## Finish implementation

If any task or validation remains open, stop before convergence. Otherwise, when the developer has authorized completion of the feature, run the central `speckit-implement` command for its final checks. Tell it that workers have completed the assigned tasks. Follow its checklist and hook requirements. Keep member edits with the workers.

After implementation completes, invoke the installed `speckit-converge` in the central repository. Keep the local dependencies in place. Require both Crossrepo convergence hooks to run. Stop after the result. If the review adds tasks, handle them in a separate approved iteration. Never infer convergence from a verified increment.
