---
description: Trace a feature across repositories and add the affected work, checks, and rules to the central plan.
scripts:
  sh: .specify/scripts/bash/check-prerequisites.sh --json --require-spec
  ps: .specify/scripts/powershell/check-prerequisites.ps1 -Json -RequireSpec
  py: .specify/scripts/python/check_prerequisites.py --json --require-spec
---

# Review the impact across repositories

Before working on a prepared feature, run `python3 -B .specify/extensions/crossrepo/scripts/python/handoff.py guard --branch "$BRANCH" --session "$SESSION"`. Use the feature branch and repeat any setup `--base` override. Use this session's UUID or generate one once. Never copy a claim ID from another session. On failure, stop and report the ownership or access issue.

Run after Spec Kit writes the plan. Work from the central repository. Edit only the active feature's `plan.md`. Leave task files, member code, and workspace settings unchanged. Do not start implementation or dispatch workers.

## Load the feature and workspace

1. Run `python3 .specify/extensions/crossrepo/scripts/python/check.py`. Stop on any error.
2. Run `{SCRIPT}`. If the check fails, report the error and stop. Read `FEATURE_DIR` from the JSON result. Read the feature's `spec.md`, `plan.md`, and any contracts or data model.
3. Run `specify workflow run multirepo-check -i dispatch=external -i "feature=<FEATURE_DIR>" --json`. Pass the resolved path as part of one literal argument. Require status `completed`. Open `.specify/workflows/runs/<run_id>/state.json` and read `step_results.check.output`. If the reported feature differs from `FEATURE_DIR`, stop and report both paths.
4. Read `.specify/workspace.yml` and every entry in `members`. Keep distinct IDs that share a checkout. Before task generation, `participant` can be false for everyone and `waves` can be empty.
5. Check every member's `status` and `reason`. Report any status other than `ready`. If a checkout or required rule is missing or unreadable, report the member and path and stop before editing. Never treat missing evidence as proof that a member needs no work.

## Trace each changed interface

Read the central `AGENTS.md`, workspace constitution, and `.specify/memory/domain.md` where present. Follow relevant references to project guidance. For each member, read its own instructions, declared `constitution`, and local constitution where present. Skip unfilled Spec Kit templates. Apply the most restrictive applicable rule. Raise incompatible requirements with the developer.

1. Identify the owner of each changed operation, field, or event. Check the contract, implementation, and any relevant `specs/baseline/<id>/spec.md`. Confirm baseline claims against current files.
2. Follow `depends_on` in both directions to find producers and dependents. It orders dispatch. Trace `communicates_with` in both directions for runtime callers and intermediaries. Runtime links do not impose an execution order.
3. Search every member for the changed route, operation, field, and related identifiers. Check configurations and code even when the manifest lists no link. A client may validate the response without importing a package.
4. For an API change, trace the schema, backend handler, gateway routing and filters, frontend calls and validation, mocks, and fixtures. Check each separately, including components in one checkout. For other changes, follow the equivalent producer and consumer paths.
5. Cite a file and line for each finding or identify the developer's stated requirement. Distinguish observed behavior from proposed changes. Record gaps as open questions. Ask for clarification when ownership or scope remains uncertain.

## Update the central plan

Add one `## Cross-repository impact` section. On a repeat run, revise it in place. Keep unrelated work and developer decisions intact. Flag contradictions with the existing design for review.

- Account for every member ID. Use `repo: <id>` to identify the owner. Specify what must change, what needs verification only, or why no work applies. Cite the evidence and name the affected paths. Keep separate entries for independent responsibilities such as client calls and mocks.
- Give workers the shared rules and each owner's specific instructions. Include paths to the applicable `AGENTS.md` files, required guides, and skills. Label paths relative to the central root or the named member root so another clone can resolve them. Keep local rules scoped to that member. Workers read this plan alongside upstream's constitution bundle.
- Describe short, testable increments. For a shared package, name the commands to build it and refresh every importing consumer. Include consumers without code changes. Identify the files, digest, or resolved local paths that prove which build each consumer loads. Two builds can share a version.
- Identify the verification-only member that checks those installs after the producer and before consumer dispatch. Each importing worker must depend on that check. Flag missing workspace entries for review. Identify independent work that can run in parallel. Include separate checks for consumers that use only the wire format.
- For a package release, identify the version source, registry, release job or manual steps, and any tag rule. Include the commands to replace local installs and verify the published version in every consuming checkout. Check the central repository too.
- Name the project's type checks and tests. For visible behavior, give the browser steps, inputs, and expected results. Identify any commands to restart the application after a refresh. Mark manual checks and gaps explicitly. If a consumer exposes a contract flaw, return to the producer, refresh all copies, and repeat validation. Keep the local build through convergence.

Include a step to recheck branches and working trees before the first code edit. Require a developer decision on unrelated changes.

Compare the finished section with the manifest and the changed interfaces. Present the plan, unresolved questions, and risks to the developer for review. Stop before implementation.
