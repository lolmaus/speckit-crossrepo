---
description: Verify the full feature against the local builds before Spec Kit reviews the implementation.
scripts:
  sh: .specify/scripts/bash/check-prerequisites.sh --json --require-spec --require-tasks --include-tasks
  ps: .specify/scripts/powershell/check-prerequisites.ps1 -Json -RequireSpec -RequireTasks -IncludeTasks
  py: .specify/scripts/python/check_prerequisites.py --json --require-spec --require-tasks --include-tasks
---

# Check the feature before convergence

Before working on a prepared feature, run `python3 -B .specify/extensions/crossrepo/scripts/python/handoff.py guard --branch "$BRANCH" --session "$SESSION"`. Use the feature branch and repeat any setup `--base` override. Use this session's UUID or generate one once. Never copy a claim ID from another session. On failure, stop and report the ownership or access issue.

Run as the mandatory `before_converge` hook in the central repository. Keep review and release on hold. Discard any previous convergence result.

1. Run `{SCRIPT}`. Use the returned `FEATURE_DIR`. Confirm that `speckit-implement` finished its completion checks for this checklist. If it has not, stop before the assessment.
2. Read the central plan, tasks, and workspace. Map the feature paths to the member checkouts. Include every implementation and verification-only member for the feature. Account for each closed central task without an assignment. Check the evidence for manual tasks. Stop on missing evidence, open work, or an unexplained omission.
3. For each shared package, require the install check from the plan. Check that its commands cover every importer and identify the current local build. Leave the local installs in place. Review every verification command and confirm existing authorization for the local workflow gates and checks.
4. Run the helper from the central repository. Substitute the absolute feature path and the complete list of member IDs.

```bash
python3 -B .specify/extensions/crossrepo/scripts/python/convergence.py before --feature specs/001-demo --members lib installed front back
```

On failure, stop convergence. Report the open IDs or failed checks. Keep release blocked until the cause is resolved and the entire review succeeds.

On success, retain the exact arguments and `review` value for this invocation. The initial result has `converged` set to false. Return to `speckit-converge` and assess the current member code against the central artifacts. Use the plan's path mappings and applicable constitutions. A passing test alone cannot establish that the implementation satisfies the specification.

Leave all fixes for a separate iteration. Only the core command may append findings to the central checklist.
