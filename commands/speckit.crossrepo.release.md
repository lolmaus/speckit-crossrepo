---
description: Check library publication and verify the published dependency in each consumer.
---

# Replace local installs after publication

Before working on a prepared feature, run `python3 -B .specify/extensions/crossrepo/scripts/python/handoff.py guard --branch "$BRANCH" --session "$SESSION"`. Use the feature branch and repeat any setup `--base` override. Use this session's UUID or generate one once. Never copy a claim ID from another session. On failure, stop and report the ownership or access issue.

Run from the central repository for one package. Follow the project instructions for release commands, checks, and permissions.

## User input

```text
$ARGUMENTS
```

## Confirm the release

1. Read the feature plan, workspace, and relevant project instructions. Require a clean native assessment and the successful Crossrepo post-hook in this session. Keep its `review` value, feature path, and member IDs. If evidence is missing or the implementation changed, stop and repeat convergence with the local installs.
2. Use `speckit-crossrepo-review` to confirm that the host merged the reviewed library change into the intended target. Record the merge revision. A closed review or a deleted branch cannot establish a merge.
3. Identify the package, registry, exact expected version, and release procedure from the approved change and project rules. Check the changelog when applicable. If the project uses release tags, identify the tag and the full release commit ID independently of the tag. CI can create a separate release commit. Verify that it includes the merged change.
4. Inspect the central repository and every member for imports and dependency overrides. Include consumers without implementation tasks. Check the plan against manifests, lockfiles, workspace settings, and actual resolution. Identify the commands to replace local installs and verify each consumer. Resolve gaps before changing any install.

## Follow publication

For automatic publication, inspect the release job for this change. Monitor it with the project's tools. If it is pending and monitoring is unavailable, report the job and the next check. Keep consumers on their local builds.

For manual publication, check the registry and previous attempts first. Run only the authorized release steps in the project's required directory and revision. If the result is uncertain, check the registry and job history before retrying. Never publish a second time to resolve a timeout.

If publication fails, inspect the failed job, version source, and release notes. Report the failed step, evidence, and owner. Keep delivery blocked. Never move a tag or substitute a different version.

## Check availability

Use the project's reviewed, read-only checks. The registry check runs in the producer. Require it to query the intended registry for the exact package and version. A cached build or the latest version alone is insufficient.

Each consumer check runs in its own directory. Require it to check the resolved package, version, registry source, lockfile, and absence of local overrides. Include the relevant type checks and tests. Each command must exit nonzero on any failure. The helper sets `CROSSREPO_PACKAGE` and `CROSSREPO_VERSION`. Keep credentials out of commands and logs.

Replace the example values with the approved inputs. Pass each command as one literal argument. Repeat `--consumer` for every importing member. Add `--central-check` with its command if the central repository imports the package. Omit the three tag arguments only if the project does not use release tags.

```bash
python3 -B .specify/extensions/crossrepo/scripts/python/release.py available \
	--feature specs/001-demo --members lib installed front back --review <post-hook-value> \
	--producer lib --package @demo/contract --version 1.2.0 \
	--remote origin --tag v1.2.0 --commit <release-commit> \
	--registry-check 'node scripts/check-registry.cjs' \
	--consumer front 'node scripts/check-install.cjs && node check.cjs' \
	--consumer back 'node scripts/check-install.cjs && node check.cjs'
```

On any failure, stop before upgrades. Inspect the error and the feature's `verification/release-*.log` files. Distinguish a missing version from a failed lookup. Report who needs to act. On success, compare the returned package, version, and consumers with the plan. Keep the `release` value. At this stage, `verified` is false.

## Upgrade and verify

1. Check permissions, branches, and working trees. Preserve unrelated work. Use the project's commands to remove temporary overrides and install the exact release in each consumer. Review the dependency and lockfile diffs. If interrupted, inspect each install before resuming. Preserve correct installs and repeat availability checks before further upgrades.
2. Repeat the helper command with `verify` in place of `available`. Append `--release` with the returned value. Keep all other arguments unchanged. Require success and `verified` set to true.
3. Repeat the planned integration and browser checks against the published package. Keep manual checks open until confirmed. If any check fails, report affected consumers and hold all consumer delivery. Correct the cause within the authorized scope and repeat verification.
4. Report the release evidence, resolved versions, removed overrides, remaining changes, and check results. Identify the next action and its owner. After all checks pass, recommend `speckit-crossrepo-finish` for consumer delivery. Stop before consumer commits or reviews. Never finalize the central feature here.
