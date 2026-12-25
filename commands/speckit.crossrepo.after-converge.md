---
description: Check the native convergence result and route outstanding findings to the next iteration.
---

# Check the convergence result

Before working on a prepared feature, run `python3 -B .specify/extensions/crossrepo/scripts/python/handoff.py guard --branch "$BRANCH" --session "$SESSION"`. Use the feature branch and repeat any setup `--base` override. Use this session's UUID or generate one once. Never copy a claim ID from another session. On failure, stop and report the ownership or access issue.

Run as the mandatory `after_converge` hook in the same central session. Keep the local dependencies installed. Treat the core command's recommendation to open a review as provisional.

1. Require the current `speckit-converge` outcome and the successful pre-hook result for this invocation. If either is missing or uncertain, block release and repeat the full review.
2. Run the helper with the pre-hook's feature path, member IDs, and `review` value. Pass the actual outcome, either `tasks_appended` or `converged`.

```bash
python3 -B .specify/extensions/crossrepo/scripts/python/convergence.py after --feature specs/001-demo --members lib installed front back --review <value> --outcome <outcome>
```

If Spec Kit appended findings, report each new task ID, its source, its owner from the plan, and the checks to repeat. Resolve ambiguous ownership with the developer. Keep central work with the coordinator. Stop the review without editing member files or dispatching workers.

Route the approved member fixes through `speckit-crossrepo-iterate` using the appended IDs. Preserve completed tasks and checks. Refresh the local builds after any producer change. Repeat affected tests and browser validation. Run the final implementation checks and a fresh `speckit-converge` even if all fixes now pass.

On any failure, open task, outstanding validation, or change during review, report that release remains blocked. Only a clean native assessment and a successful post-hook with `converged` set to true satisfy the convergence prerequisite. Report the verification evidence and stop. This result applies only to the reviewed state. Repeat convergence after changes or a lost session.

On success, retain the post-hook's `review` value for `speckit-crossrepo-release`. The pre-hook value identifies only the inputs. Do not commit, push, open reviews, merge, or publish.
