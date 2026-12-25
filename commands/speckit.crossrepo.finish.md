---
description: Verify member merges, finalize the central feature, and confirm the central merge.
---

# Finish a feature

Before working on a prepared feature, run `python3 -B .specify/extensions/crossrepo/scripts/python/handoff.py guard --branch "$BRANCH" --session "$SESSION"`. Use the feature branch and repeat any setup `--base` override. Use this session's UUID or generate one once. Never copy a claim ID from another session. On failure, stop and report the ownership or access issue.

Run from the central repository. Keep the feature open until the host confirms every required merge, including the central one. Follow project rules for checks, approvals, and documentation.

## User input

```text
$ARGUMENTS
```

## Deliver the members

For a status request, perform only read-only checks. On a retry, look up existing reviews before any write. If the central review is already open, check the pushed artifacts and resume that review. If it has merged, go to [Confirm completion](#confirm-completion). Never repeat a completed delivery step.

1. Read the active specification, plan, central checklist, and member tasks. Confirm the current convergence result and the planned validation, including manual checks. For a package release, require `speckit-crossrepo-release` to have verified all upgrades. If any prerequisite is missing, report the next step and stop.
2. Compare the plan with every checkout, including consumers without implementation tasks. Group members that share a checkout. Account for each change and identify checkouts that need no delivery.
3. Use `speckit-crossrepo-review` for authorized member commits, pushes, and reviews. Track independent reviews together. If feedback changes the implementation, repeat the affected validation, convergence, and release steps before continuing.
4. Refresh each review through the project's Git host tools. Confirm the repository, source, target, reviewed head, merged state, and resulting commit. For a squash, use the squash commit as the merge revision. A closed review or a deleted branch alone cannot establish a merge. If evidence is missing, ambiguous, or stale, report the blocker and its owner. Leave the central artifacts and review untouched.

## Check the member merges

Run the following command before editing central artifacts. Use the feature path and member IDs from convergence. Supply the branch and any `--base` override from setup. For each merged checkout, pass one member ID and the two full commit IDs from the host. Include the producer and every changed consumer. Keep commit IDs in the session unless the project requires them in a file.

```bash
python3 -B .specify/extensions/crossrepo/scripts/python/finish.py \
	--feature specs/001-demo --branch feat/123/new-widget \
	--members lib installed front back \
	--merged lib "$LIB_HEAD" "$LIB_MERGE" \
	--merged front "$FRONT_HEAD" "$FRONT_MERGE" \
	--merged back "$BACK_HEAD" "$BACK_MERGE"
```

On failure, preserve all work and stop. Require `members_merged` to be true. At this point `complete` is false. For a status request, report the results and stop.

## Finalize the central artifacts

1. Reconcile the specification, plan, contracts, and task records with the delivered behavior. Follow project conventions for the specification status. Record the member review links, published versions, and validation results in the plan unless the project specifies another location. Update existing entries on retries. Preserve the original requirements and task IDs. Never close an open task just to finish.
2. Inspect the feature diff and run the project's central checks. Exclude credentials, local paths, and transient workflow files. If the delivered behavior contradicts a requirement, stop and report the discrepancy.
3. Use `speckit-crossrepo-review` for the authorized central commit and push. Repeat the helper command with `--central` followed by the pushed head. Require success before opening or updating the central review. The feature remains open.
4. Use the review command to create or reuse the central review and track it through checks, feedback, and merge. Require separate authorization for approval and merge. After any correction, recheck the affected evidence and the new head. Preserve completed merges.

## Confirm completion

Refresh all reviews and confirm their source and target branches. Repeat the helper command with `--central` followed by the reviewed head and the central merge revision. Require `complete` to be true. Report the merged reviews, target branches, package versions, and validation results. If any check fails or the central review remains open, report the pending action and its owner. Do not create a follow-up commit to record completion.
