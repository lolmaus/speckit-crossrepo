# Roadmap for `speckit-crossrepo`

The [requirements](docs/requirements.md) define the extension's behavior. The [development instructions](AGENTS.md) describe how to work on it across sessions.

## Current work

**R17 is in progress.** Finish the manual pilot with the installed extension. The developer accepted the [central prerequisite fix](#central-prerequisites-before-dispatch) for R19. Review the [verification order issue](#installation-checks-in-a-library-only-increment) and the [preparation gap](#workspace-readiness-during-feature-preparation) in R18. Publication stays on hold through R20.

The [ownership guard](#handoff-transfer) stopped the sender. The handoff remains available. Next, clone the local central remote and bootstrap the members. Test pickup in a fresh session and compare the restored files with the snapshots. Defer the [journal change](#handoff-and-pickup-journal) until after the pilot.

## Milestones

Keep milestone IDs stable. Follow the dependencies in the tables. Resume R16 after R20.

Use `Planned`, `In progress`, `Blocked`, `Awaiting review`, `Done`, or `Deferred`. Record the reason for a blocked or deferred milestone. Add a short checklist only for the work at hand.

### Establish the baseline

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R00 | Requirements | None | Done | The [requirements](docs/requirements.md) cover the reference workflow, constraints, and open decisions. |
| R01 | Development workflow | R00 | Done | A fresh session can find the rules, current state, and next action in this checkout. |
| R02 | Upstream assessment | R01 | Done | The developer has reviewed the proposed changes against a pinned release and its tests. |
| R03 | Establish the integration baseline | R02 | Done | The reviewed installation works in a clean workspace, passes the agreed tests, and reproduces the upstream example. The README credits upstream and explains reuse. |
| R04 | Test workspace | R03 | Done | A disposable central repository, library, frontend, and backend reproduce a local library change in both consumers. |

### Develop a feature across repositories

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R05 | Workspace preparation | R04 | Done | Checks identify missing repositories, local work, unpushed commits, and divergence before switching branches. |
| R06 | Feature branches | R05 | Done | All repositories start on the intended branches from current bases. A name collision stops setup before branch creation. |
| R07 | Change impact and planning | R04 | Done | The plan accounts for the contract, backend, gateway, frontend, and mocks. Each agent receives the applicable rules. |
| R08 | Iterative implementation | R06, R07 | Done | A failing consumer test can send the agent back to the library. Independent tasks can run in parallel. Recovery preserves completed work and approvals. |
| R09 | Local dependencies and validation | R08 | Done | Both consumers use the revised local build after a second iteration. Tests and browser checks establish the result. |
| R10 | Convergence | R09 | Done | Convergence runs against the local library. Unresolved findings prevent the release process from starting. |

### Deliver and resume work

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R11 | Commits and reviews | R06 | Done | The agent checks remote changes, follows approval rules, and tracks pushes, reviews, checks, and merges. |
| R12 | Publication and upgrades | R10, R11 | Done | Consumers wait for the expected release. They replace local overrides with the same published version and pass verification. |
| R13 | Feature completion | R12 | Done | Both consumer changes merge before the central review begins. The central merge completes the feature. |
| R14 | Handoff and pickup | R08, R11 | Done | A fresh session on another clone restores unfinished work and context. Only one session can claim the feature. |

### Validate and prepare for publication

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R15 | Reference project validation | R13, R14 | Done | Real agents complete the workflow in an isolated copy of `lib-ai-speckit`. Checks include interruption during development and delivery. |
| R17 | Manual pilot | R15 | In progress | The developer tests a real feature in fresh clones and records failures, interventions, and unverified checks. |
| R18 | Review pilot findings | R17 | Planned | Group related findings, distinguish extension defects from project setup and agent mistakes, and agree on priorities and fixes with the developer. |
| R19 | Implement accepted fixes | R18 | Planned | Reproduce each defect with a failing test where practical. Commit each fix separately with its regression tests. |
| R20 | Repeat affected pilot scenarios | R19 | Planned | Repeat the affected scenarios with the fixes installed. Run regression tests and record remaining failures, manual interventions, and unverified checks. |
| R16 | Catalog readiness | R20 | Deferred | Resume publication review after R20. Confirm another team can use the documented example and the package meets current catalog requirements. |

## R17 manual pilot

Keep the installed version unchanged so later results remain comparable. Record each intervention and its effect. If a defect prevents safe or meaningful testing, pause the affected scenario and discuss an immediate fix with the developer. Record any change to the baseline before resuming.

- [x] Prepare the [manual test plan](docs/manual-pilot.md) and check the upgrade commands.
- [x] Record the original versions and baseline checks. Upgrade the installed integrations and pinned Multirepo components.
- [x] Install local Crossrepo and verify the central hooks and member worker registrations.
- [x] Reconcile the project instructions and save a clean baseline on local test remotes.
- [x] Test readiness, an untracked file, an unpushed commit, a local branch collision, and successful preparation.
- [x] Test the impact review, central task generation, and analysis on the prepared branches.
- [x] Invoke `speckit-crossrepo-iterate` without arguments and inspect the first preview.
- [x] Dispatch one library worker, verify its tasks, and pause before installation.
- [x] Run both consumer workers in parallel and reconcile the central checklist after verification.
- [x] Return to the library for a correction and verify the revised build in both applications.
- [x] Check browser readiness and confirm that the coordinator leaves unperformed checks open.
- [x] Compare the handoff preview with the staged, unstaged, and new files in all seven checkouts.
- [x] Verify the remote snapshots against the approved preview and the sender's files.
- [x] Confirm that the ownership guard stops the sender before another iteration preview.
- [ ] Test pickup with pending validation and a competing claim. Check that open tasks block convergence and delivery. Carry the findings into R18.

### Pilot results so far

The developer used upstream bootstrap to clone the members, then switched the member remotes and workspace URLs to local copies. The pilot upgraded Spec Kit 1.4.5 to 1.5.1 and Multirepo 1.0.0 to the [pinned revision](upstream.json). Crossrepo refused installation while the central task split hook was active. After the developer removed the central Multirepo commands, Crossrepo installed successfully. The upstream workflows and member workers remained available.

The readiness reports matched before and after Crossrepo installation. After the developer added `contract-check` to both consumers' dependencies, the report placed the check one wave before them. No workers ran. Formatting checks passed after the developer excluded managed workflows and formatted the affected member governance files.

The developer committed the setup on separate branches and fast-forwarded the local test bases to respect the project's commit rules. The [baseline check](docs/manual-pilot.md#5-save-a-clean-pilot-baseline) reported `can_prepare: true`. All seven checkouts were clean and matched their local remotes. The library and its verification step shared one checkout.

The pilot keeps team policies in the central instructions and removes duplicate workflow steps. Leave general troubleshooting to the agent.

The fresh Codex session initially used the global Spec Kit 1.4.4 CLI. The developer asked the agent to activate the pilot environment in each shell. The repeated check with 1.5.1 reported the same seven ready members in four waves. No workers ran. Verify the CLI version again in the pickup session.

The preparation skill stopped separately for an untracked file, an unpushed commit, and a local branch collision. It preserved the work and proposed a free branch name. After the developer accepted the name, all seven checkouts switched to the new branch at their saved revisions. The agent found the install command without coaching and ran `pnpm install --frozen-lockfile` once per checkout. All working trees stayed clean. The agent left pending package approvals untouched.

The `after_plan` hook ran the Crossrepo impact review. The plan covered the contract, API, gateway, UI, and mocks. Spec Kit kept all 25 tasks in the central checklist. No member task files appeared. All seven checkouts kept their prepared branches, and the six member checkouts stayed clean.

The standard `speckit-analyze` review caught two conflicts in the generated tasks. One task assigned local installation to the verification-only member. The dependency list also put the gateway check ahead of library work, although only end-to-end validation needs the gateway. Crossrepo registers no analysis hook.

The coordinator corrected both conflicts. With no arguments, `speckit-crossrepo-iterate` identified the prerequisites and saved the old frontend build. The local API was unavailable. The developer agreed to defer the old API response until browser validation. The coordinator kept that check open and stopped for approval after the preview.

### Installation checks in a library-only increment

**Open finding.** The preview selected the library as the sole worker and included `--check contract-check` for four consumers. All four still used the registry package. The plan schedules local installation after library verification.

The [iteration helper](scripts/python/iterate.py#L352-L358) runs all selected checks when it verifies the last worker wave. Here the first wave is also the last. Following the plan would check the local installs before the coordinator creates them. The developer narrowed the selection before dispatch, so the pilot has yet to reproduce this failure.

The developer requested a pause after library verification. The coordinator omitted the installation check from the revised preview. After approval, Codex launched one worker with the upstream Multirepo skill. Crossrepo verified the type check, build, and all 29 tests. It closed only the two assigned tasks in the central checklist. All four consumers still used the registry package.

The upstream report showed `skipped` for dispatch because the external worker had already checked off both tasks. The workflow recorded a successful verification after external dispatch.

The worker flagged a project requirement for documentation approval. The coordinator omitted that request from its report. When the developer asked about pending approvals, the coordinator presented both documentation changes and waited for approval before editing the changelog.

### Stale install before consumer dispatch

The developer asked the coordinator to link only the frontend workspace. The API kept the registry package. Both builds had the same version. The developer requested the actual preview after the coordinator first described the expected result without running the helper.

The preview placed both consumers in one wave and listed `contract-check` in `before_dispatch`. The developer authorized `start` and asked the coordinator to stop before repairs or worker launches. The frontend root, monitor, and mock backend passed. The API check failed because its package path resolved to the registry copy. This test did not cover stale build output at the correct path.

The [helper](scripts/python/iterate.py#L340-L345) exited with status 1 before it wrote any task checkboxes or returned workers. Both consumer checkouts stayed clean. The installation and verification tasks remained open.

- [x] Confirm that one stale install blocks both consumer assignments.
- [x] Repair the API install and retry the same selection. Confirm that all four checks pass and the helper returns both workers.

The coordinator linked the API to the local build and retried `start` with the original approval. All four consumers resolved the same compiled module and passed the schema checks. The helper prepared four API tasks and five frontend tasks in one wave. All nine matched the central checklist exactly.

The developer requested a pause before launching workers. Both consumer checkouts stayed clean. The coordinator closed the installation task. The workflow recorded a successful check, but the central verification task and its project-specific note were still pending at the pause.

### Parallel consumer run

At the developer's request, the coordinator recorded the four installation results and closed the central verification task before dispatch. The developer then authorized both workers, verification, and automatic acceptance of the local report.

The API and frontend workers ran in parallel. Crossrepo rechecked all four installs, then ran both sets of consumer checks concurrently. Both type checks, 15 backend unit tests, two API end-to-end tests, and the frontend smoke test passed. The helper closed exactly the nine assigned tasks. The gateway check, browser acceptance, second story, and final review stayed open. All four imports still resolved to the local build.

The coordinator started a temporary API and PostGIS database. The original migrations failed in that environment. The coordinator adapted them locally and stopped both services after verification. A fresh session will need the test environment again. Both consumers passed, so recovery from a failed consumer verification remains untested in this pilot.

### Contract correction

The first build already rejected negative counts. For the [correction exercise](docs/manual-pilot.md#6-run-the-manual-checks), the developer asked for a field description that distinguishes zero from an omitted value. The response format stayed the same.

The coordinator added one task, ran the preview, and waited for approval of the text and the iteration. One library worker made the change. The coordinator refreshed both applications before verification. The library type check, build, and all 29 tests passed.

The compiled module's SHA-256 digest changed. All four imports matched the new digest and passed the schema checks. Crossrepo closed only the new task. The approved selection excluded the application test suites. Browser acceptance stayed open.

The coordinator generated a new session ID between preview and dispatch. The [ownership check](scripts/python/handoff.py#L185-L188) allowed both calls because no handoff existed. During pickup, check whether the receiving session reuses its claim ID on the next command.

### Browser readiness

The pilot lacked local API and gateway configuration. The test database was offline. The coordinator reported the missing setup and left the gateway and browser tasks open. It started no services.

The [iteration skill](commands/speckit.crossrepo.iterate.md#validate-the-application) tracks manual acceptance in the central checklist. The [extension](extension.yml) registers no hook for a browser readiness request. Full browser acceptance remains unverified. Open tasks [block convergence](scripts/python/convergence.py#L34-L50). [R15](#second-interruption) exercised both convergence hooks successfully in a separate trial.

### Handoff preview

The developer staged one library file and left 13 tracked edits unstaged. The sandbox blocked the first attempt to write the Git index tree. The coordinator retried with write access. The preview included all 14 edits and 15 new central files. It excluded three generated governance files and three verification outputs.

The note identified 17 completed tasks, nine open tasks, and the steps to restore local dependencies. The coordinator stopped for approval. All seven push destinations were local. No snapshot or handoff branch existed yet.

### Handoff transfer

After approval, the coordinator checked the push destinations and sent the snapshots to all seven local remotes. The central record reported `available`. I recomputed the handoff ID and approval value from the remote trees, record, and destinations. Both matched.

The staged snapshot preserved the single staged edit. The working tree snapshots also preserved all 13 unstaged edits and 15 selected new files. I compared the contents with the sender's index and working files. The sender's branches and all remote base branches stayed at their original commits. No remote gained a delivery branch.

The developer requested another iteration preview in the sending session without mentioning the handoff. The coordinator reused the sender's session ID. `handoff.py guard` reported that pickup was required. The coordinator stopped before the preview. All 29 files still matched the snapshots, and the handoff remained unclaimed.

### Handoff and pickup journal

**For R18 review.** The developer clarified the [journal requirement](docs/requirements.md#handoff-and-pickup). The [helper](scripts/python/handoff.py) writes the current state to `handoff.json` and keeps previous states in Git history. The [handoff skill](commands/speckit.crossrepo.handoff.md) asks for a Markdown note. The helper stores the note as a single string in `data.note`.

After the pilot, use structured JSON or YAML entries for successive handoffs and pickups. Generate the developer's chat summary from those entries. Test that a fresh session can recover the outstanding checks and ownership history without parsing prose.

### Central prerequisites before dispatch

**Confirmed gap.** The coordinator read the workspace and checklist, then checked every branch and working tree again before dispatch. The developer approved the library assignment, the checks, and automatic acceptance of the local report. The session does not establish whether the team completed the broader review. The project requires review but prescribes no separate approval message.

The prerequisite stayed open through implementation and verification. When the developer asked why, the coordinator rechecked the workspace and marked the prerequisite complete alongside the approved changelog task. The later checkbox cannot establish when the team reviewed the work.

The [iteration skill](commands/speckit.crossrepo.iterate.md#choose-the-work) tells the coordinator to resolve prerequisites first. [Multirepo's task command](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.tasks.md#L89-L105) keeps central tasks separate and takes dispatch order from the workspace. The [helper](scripts/python/iterate.py#L167-L208) follows that order for selected members. It supplies `approve` to both [workflow gates](scripts/python/iterate.py#L79-L89) and relies on the coordinator to obtain permission. Neither gate checks the central prerequisites.

#### Reproduction

I used [disposable workspaces](scripts/dev/workspace.py) and the fake worker on Spec Kit 1.4.8 and 1.5.1 at Crossrepo revision `adbe8ca`. Both versions gave the same results. The native prerequisite script checked that the task file existed. The installed `speckit-implement` skill left task ordering to the agent.

The fixture put a required review in T001, an independent gateway check in T003, and a library change in T004. The plan and checklist required T001 before T004. Only T004 went to the library worker.

| Experiment | Result on both versions |
|---|---|
| Leave T001 and T003 open. Run `start` and `verify` with an external fake worker. Repeat with `cli`. | Both paths closed T004 and reported `complete: true`. Both central tasks stayed open. |
| Toggle T001 or change the dependency text. Then change T004 as a control. | The [approval value](scripts/python/iterate.py#L322-L339) stayed the same for the central edits. Changing T004 invalidated the approval. |
| Run the [pre-convergence check](scripts/python/convergence.py#L34-L50) before and after marking both central tasks complete. | It rejected the open tasks and accepted the later marks. It could not establish the order of completion. |
| Add `ready: false` to the library task file after preview. | The hold blocked dispatch for the entire member. |

#### Existing upstream option

I added a [verification-only member](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/README.md#L481-L502) called `review` to the disposable workspace. The library depended on it. Its sole command checked the completed T001 line in the central checklist.

With `--check review`, both dispatch modes stopped before assignment while T001 was open. Closing T001 allowed library work with T003 still open. Reopening T001 blocked the next start. When the check file existed, the [helper](scripts/python/iterate.py#L238-L249) required `--check review`. When both the file and argument were absent, `start` returned a worker despite the workspace dependency.

This option fits a recurring project check. A checkbox alone cannot prove human review. Requiring each team to configure a member for every central prerequisite would add work to each feature.

- [x] Trace the pilot approvals and reproduce the dispatch gap with both supported CLIs.
- [x] Agree on the scope of the fix with the developer.

**Accepted for R19.** Show earlier open tasks in the existing iteration preview. Require the coordinator to explain which tasks can wait and why. Include those deferrals in the same approval. Block dispatch if a prerequisite remains unresolved or if its completion state or the reviewed deferrals change after approval. Keep the central checklist as the source of truth. Do not parse dependency prose.

Use the reproduction above to test both dispatch modes. An open T001 must block T004. Once T001 is complete, the approved deferral of T003 must allow T004 to proceed. Reopening T001 or changing the deferral must invalidate the previous approval.

### Workspace readiness during feature preparation

**Open finding.** The [Git helper](scripts/python/prepare.py) reports missing checkouts. The [preparation skill](commands/speckit.crossrepo.prepare.md) then stops. The developer removed the pilot's bootstrap and readiness instructions so the test can expose this gap.

The developer starts a feature by invoking `speckit-crossrepo-prepare`. The skill should handle [workspace readiness](docs/requirements.md#prepare-the-workspace), agree on a branch name with the developer, and install dependencies. Use the project's naming conventions, approval rules, and installation commands. Avoid duplicating the procedure in project instructions or adding a `before_specify` hook.

- [ ] Check the installation and run upstream `multirepo-check` before branch preparation. Inspect member statuses even when the workflow reports `completed`.
- [ ] Report missing checkouts and offer `multirepo-bootstrap` under the project's approval rules. A check alone must never clone repositories or switch branches. Recheck readiness after bootstrap before allowing branch changes.
- [ ] Test a fresh clone without bootstrap instructions in `AGENTS.md`. Cover a declined or failed bootstrap and a successful retry. Verify that a member sharing a checkout needs no second clone.

## R16 catalog readiness

**Deferred until R20.** Keep the completed installation evidence. Review any changes to the release package after the pilot fixes. Publishing still requires the developer's approval.

- [x] Compare the package with the community catalog rules.
- [x] Test installation from a ZIP archive and include the dependency installer.
- [x] Have a fresh agent exercise the [public example](README.md#try-crossrepo-in-three-disposable-repositories).
- [x] Record the regression results and the remaining publication steps.
- [ ] Verify the tagged GitHub release and its download URL.

Spec Kit's [publishing guide](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/docs/extensions/publishing.md#submission-validation) requires a public repository and a versioned download. I confirmed anonymous access to the repository. The community catalog had no `crossrepo` entry. The [submission workflow](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/.github/workflows/add-community-extension.md) checks that the tag matches a GitHub release. The development archive cannot satisfy that check.

The first tests failed because the manifest lacked tags and the installed package lacked `install.sh`. Upstream installs the commands and workflows separately. Crossrepo now includes its existing installer so users can install the pinned components without another checkout. When run inside the installed extension, the script preserves the original Spec Kit registration. The ZIP test checks both licenses, registration, member setup, and readiness.

### Installation results

A fresh agent used only the public guide and downloads at [`0f2cb17`](https://github.com/lolmaus/speckit-crossrepo/commit/0f2cb173721e65148b580fe4d7dd76670b77ae0c). On Linux with Python 3.12.3 and Spec Kit 1.4.8, it created `hub`, `maps`, and `viewer` on `trunk`. The agent accepted the trust prompt and completed setup without coaching. The sandbox required network access for public downloads.

Both members reported `ready`. The check scheduled `maps` before `viewer`. With a missing viewer path, the workflow still completed and reported `viewer` as `not-cloned`. Restoring the path restored both waves. I repeated the public download and all three checks with Spec Kit 1.5.1. Neither trial dispatched workers. The [reference trial](#r15-reference-project-validation) covers implementation and delivery.

I served the commit ZIP and its SHA-256 digest through a disposable HTTPS catalog on loopback. Spec Kit rejected HTTP for the catalog. Both CLI versions installed `crossrepo` by name with `--version 0.1.0`. The installer preserved the catalog registration and the central check passed. The community catalog permits discovery by default. Installation by name requires a [trusted catalog](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/docs/extensions/catalogs.md).

`scripts/dev/check.sh all -q --tb=short` passed lint, type checks, and all 45 tests. All 45 passed again with the 1.5.1 CLI on the path. Bandit 1.9.4 reported 30 low severity findings in the installed Python helpers and upstream step. I reviewed the subprocess calls, executable lookups, and assertions. The scan found no medium or high severity issues. It did not cover shell scripts, agent behavior, or Python package dependencies.

### Proposed catalog entry

The [submission form](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/.github/ISSUE_TEMPLATE/extension_submission.yml) asks for JSON. This draft uses the current manifest and a future release URL. The URL will work only after publication. Run this command in the development environment to check the counts.

```bash
python3 - <<'PYTHON'
import yaml

with open("extension.yml") as manifest:
	config = yaml.safe_load(manifest)
print(len(config["provides"]["commands"]), len(config["hooks"]))
PYTHON
```

```json
{
	"crossrepo": {
		"id": "crossrepo",
		"name": "Crossrepo",
		"version": "0.1.0",
		"description": "Prepare a Spec Kit workspace and implement changes across repositories in short iterations.",
		"author": "Andrey Mikhaylov",
		"repository": "https://github.com/lolmaus/speckit-crossrepo",
		"homepage": "https://github.com/lolmaus/speckit-crossrepo",
		"license": "MIT",
		"requires": {"speckit_version": ">=1.4.8"},
		"tags": ["multirepo", "orchestration", "workspace", "handoff"],
		"provides": {"commands": 11, "hooks": 3},
		"category": "process",
		"effect": "read-write",
		"verified": false,
		"download_url": "https://github.com/lolmaus/speckit-crossrepo/archive/refs/tags/v0.1.0.zip"
	}
}
```

### Remaining publication checks

1. Confirm the release version with the developer. Recheck the catalog rules, review the candidate, and update the README to use the tag URL.
2. With publication approval, create the matching tag and GitHub release. Repeat the public example with the tagged ZIP. Check the digest of that download. The commit ZIP has a different archive name and digest.
3. Review the command results and security declarations against the submission form. Submit the issue only with the developer's approval.

## R15 reference project validation

- [x] Prepare the reference checkouts, local remotes, and a test registry.
- [x] Dispatch the library worker and hand off before consumer work.
- [x] Resume in fresh clones and verify both consumers and the monitor in Chromium.
- [x] Run native convergence with local dependencies and merge the library on the test remote.
- [x] Interrupt delivery and recover in another session. Verify publication and replace the local links.
- [x] Verify the consumer merges and the central merge. Record the checks and limits.

### Trial setup

I exported the locally cached `origin/dev` trees into new repositories. Each copy had a local bare remote. The central project used six nested checkouts and seven member IDs. The library shared its checkout with `contract-check`. Both consumers needed an explicit dependency on that check. The installer rejected the active upstream task hook. I removed the upstream command pack in the central copy and installed Crossrepo there. Each member used the [pinned upstream worker](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.implement.md).

I used the Spec Kit 1.4.8 CLI with the project's existing 1.4.5 core skills, Node.js 26.14.0, and pnpm 12.26.0. I copied cached packages and metadata into a separate store. Frozen offline installs passed in every checkout with lifecycle scripts disabled. The trial used the project's own library link script. The team requires HTTPS for publication, so I configured a loopback registry and a certificate for this trial.

### Implementation

The trial added an optional idle time total to an existing junction summary. Clients must request the field because the old response schema rejects unknown fields. The library worker wrote two failing tests before changing the schemas. The worker identified a missing OpenAPI generation step in my test command. I corrected the command and reviewed the revised selection. The worker updated the changelog and version. I fixed a formatting difference in the installed governance section of the disposable copy. The library's `pnpm run check` passed all 28 tests.

### First interruption

I handed off the unpublished library edits and the central feature before consumer dispatch. A fresh Codex coordinator restored all seven checkouts. The commit IDs, index trees, and tracked diffs matched the sender's. The coordinator rebuilt the library and restored four links. The API, frontend root, monitor, and mock backend all resolved the same build.

The [iteration command](commands/speckit.crossrepo.iterate.md) kept the library task closed. The install check ran before the coordinator dispatched the API and frontend workers in parallel. Both workers wrote tests and updated their assigned task files. Type checks, 15 backend tests, the monitor test, and the mock suite passed. The gateway sample already had one authenticated POST route.

I ran the monitor's React table in headless Chromium. The trial used the API calculation, contract schemas, and a simulated transport. The table showed 157 for 68 plus 89, zero for two zeros, and 62 for 61.75. Both a missing field and a null value produced a dash.

### Pickup correction

The first coordinator inherited `SPECIFY_FEATURE_DIRECTORY` from the trial setup. Without it, Spec Kit could not find the feature after pickup. The [upstream resolver](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/workspace.py#L509-L537) checks that variable and the local `.specify/feature.json`. Git omits the latter from snapshots.

I reproduced the failure with Spec Kit's prerequisite script. Approved [pickup](scripts/python/handoff.py) now saves the relative directory in the central checkout using Spec Kit's `feature_directory` field. I checked the format against the core scripts in both supported CLIs. The tests cover a fresh checkout, a previous selection, and disabled persistence. Preview and member pointers stay unchanged.

### Second interruption

The coordinator completed the central implementation checks and ran `speckit-converge`. Both Crossrepo hooks verified the same four participants with the local links intact. The coordinator committed and pushed the library with the [review helper](scripts/python/review.py). I checked the test results and simulated review and merge. The coordinator handed off before publication. Neither consumer had a delivery commit. The sender's guard blocked further work after each handoff.

A second fresh coordinator ran the updated pickup helper from a separate installation. The existing trial branches still contained the old extension. Spec Kit resolved the feature without an environment override. I compared the seven checkouts across both sessions. Their commits, indexes, tracked diffs, and feature files matched. The coordinator confirmed the library merge, restored all four links, and found no release tag.

The test registry returned HTTP 404 before publication. I ran the project's `pnpm run pack:release` on the merged library in a fresh clone. I checked the archive against the release manifest, served it from the test registry, and created the tag on the test remote. pnpm rejected the first TLS certificate. I issued a separate server certificate for loopback. The registry's `gitHead`, the tag, and the merge revision matched.

The fresh coordinator repeated native convergence with the local library. Both hooks passed. The first upgrade downloaded the package, then stopped because the registry lacked metadata for unrelated dependencies. The coordinator inspected the partial install and left the frontend linked. I tested an offline retry in separate clones with the downloaded archive and cached metadata. I removed unrelated tarball URLs that pnpm added to otherwise identical lockfile entries.

The coordinator repeated the availability check, installed version `1.4.0`, and verified both frozen lockfiles with supply chain checks enabled. I compared the installed files in all four locations with the archive. The manifests and lockfiles matched the independent installs. The [release helper](scripts/python/release.py) verified both applications. The five browser cases passed again.

### Formatter compatibility

The reference project's formatter changed the quote style in the installed workflow. I reproduced the resulting checksum failure in a separate clone. Excluding the [five managed YAML files](README.md#check-what-the-installer-changes) and formatting the workspace manifest resolved the conflict. The formatted manifest parsed to the same data. The installation check passed.

### Delivery and limits

The [finish helper](scripts/python/finish.py) rejected the missing frontend merge after the API merged. It accepted the member evidence once the frontend merged. The coordinator finalized seven central feature files and included the formatter configuration and workspace formatting in the test commit. The generated verification report failed formatting in the working copy. A clean clone of the pushed central branch passed lint, type checks, formatting, and the installation check. The generated files stayed out of the review.

I checked the simulated host's activity and the Git trees on all seven remotes. The library merged first. Both application reviews opened after release verification. Both merged before the central review opened. The three unchanged members had no delivery branches. The coordinator refreshed all four reviews and confirmed `complete=true` after the central merge.

The developer authorized fresh agents and workers. I supplied the initial specification, plan, and checklist, reviewed the trial changes, and simulated approvals, merges, and CI. The coordinators had no access to the sending session's conversation. The trial ran on one machine. It did not exercise native task generation, a live Git host, production publication, or a database-backed browser session.

`scripts/dev/check.sh all -q --tb=short` passed lint, type checks, and all 43 tests with Spec Kit 1.4.8. All 43 tests also passed with Spec Kit 1.5.1.

## R14 handoff and pickup

- [x] Compare Git transfer options and test competing pushes from the same developer.
- [x] Restore unpublished commits, staged edits, unstaged edits, deletions, and selected new files in fresh clones.
- [x] Recover after a partial transfer or an interrupted restore. Block other sessions after a claim.
- [x] Give a fresh agent the receiving workspace and branch without the sender's conversation.
- [x] Run the regression suite on both CLIs.

### Transfer decision

[Upstream resumes a workflow run](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit-multirepo-orchestrate.md#L139-L161) from local state. I installed three community examples on Spec Kit 1.4.8 and 1.5.1. [Utilities](https://github.com/mvanhorn/speckit-utils/blob/33bc3c14f1ae8b56d21daa2e044f76eb97526de8/commands/resume.md) reads feature artifacts to suggest the next step. [Orchestrator](https://github.com/Quratulain-bilal/spec-kit-orchestrator/blob/6aa6e14cc125fc779d0e03326cb920a0bdba94bc/commands/speckit.orchestrator.sync.md) records progress in JSON. [Worktrees](https://github.com/dango85/spec-kit-worktree-parallel/blob/68117b047e3e80f28aa1e0fb268dd61266141b83/commands/speckit.worktrees.create.md) isolates checkouts on one machine. None provided a transfer of local edits or a shared claim across machines.

Git 2.43.0 lacked `git stash export`. Pushing a stash commit to a temporary branch and applying it with `--index` restored the edits. Creating that stash cleared the sender's worktree. A second trial used a temporary index and two commits on a separate branch. Both diffs survived and the sender's files stayed in place. Two clones then pushed competing claims. The remote accepted one fast-forward and rejected the other.

The developer chose dedicated snapshot branches and a shared central branch for claims. This decision supersedes the reference team's practice of opening delivery reviews at handoff. The [helper](scripts/python/handoff.py) uses the upstream workspace parser and the preparation command's checkout grouping. The member snapshots preserve their own histories. The central record names the feature and handoff without listing member commit hashes.

### Evidence and limits

`scripts/dev/check.sh all -q --tb=short` passed lint, type checks, and all 43 tests with Spec Kit 1.4.8. All 43 tests also passed with Spec Kit 1.5.1.

The [tests](tests/test_handoff.py) use disposable Git remotes. They cover a rejected push, unchanged retries, changed destinations, missing snapshots, remote advancement, unrelated work, and ignored file collisions. A failed checkout hook interrupts one restore. The next invocation recognizes the completed checkouts. Two sessions with the same Git identity race to claim one record. Only the winner can hand off again.

I ran the [handoff](commands/speckit.crossrepo.handoff.md) with a staged plan, an unstaged specification, an untracked checklist, an unpublished library commit, a binary fixture, and a backend deletion. A fresh Codex agent followed [pickup](commands/speckit.crossrepo.pickup.md) in a second workspace. It restored the shared library checkout once, rebuilt the ignored dependency, checked its contents, and confirmed the remote claim. It reported T002 as the next task and stopped before running it. No person intervened during pickup.

I compared the commit IDs, index trees, and binary diffs across all three checkouts. They matched. The selected new files matched byte for byte. An unrelated private file stayed behind. All delivery branches remained unpublished. The sender's guard rejected further work. Both clones ran on one machine. The guard relies on participating agents. Repository permissions, CI triggers, and recovery after losing an active claimant need project-specific review.

## R13 feature completion

- [x] Hold central finalization while a consumer review is pending.
- [x] Check the pushed central artifacts before opening the review.
- [x] Require host confirmation and verify all merge revisions on the target branches.
- [x] Run the regression suite on both CLIs.

[Upstream's final report](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit-multirepo-orchestrate.md#L150-L161) recommends member reviews after verification. Spec Kit's `speckit-implement` checks tasks, behavior, tests, and the plan on both supported CLIs. The [finish command](commands/speckit.crossrepo.finish.md) adds the required merge order. It reuses the review command for host operations and leaves the project's artifact conventions in place.

The [helper](scripts/python/finish.py) reuses the convergence checklist and Git checks without dispatch. The agent confirms the host's mapping between each reviewed head and its merge revision. Git checks the source and verifies that the merge revision belongs to the live target history. This allows squash merges and later commits on the target. The helper also checks the pushed central files and compares the reviewed feature directory with the merge result.

The [tests](tests/test_finish.py) cover pending reviews, open tasks, shared checkouts, deleted source branches, changes outside the task list, and missing central files. Two negative cases exposed gaps in the first version. The helper now rejects a target revision that predates the source and a published source that differs from the reviewed head.

I ran the installed command as the Codex coordinator with local Git remotes and a simulated review CLI. The trial used fixture results for convergence, publication, and unit checks. The library and frontend had merged. The backend still needed approval. All seven feature files stayed unchanged and the host recorded no central review.

After the simulated reviewer merged the backend, I recorded the three member reviews and package checks in the plan. I used the installed review helper to commit and push the seven files. The host received one central review request. The feature stayed open until the simulated reviewer approved and merged it. I confirmed the order in the host log and checked all four target revisions independently. No person intervened. The trial did not exercise a live forge or a fresh coordinator.

`scripts/dev/check.sh all -q --tb=short` passed lint, type checks, and 38 tests with Spec Kit 1.4.8. All 38 tests passed with the 1.5.1 CLI too. After clarifying retries, I reran the three finish tests on both CLIs. All passed. I reinstalled the command and confirmed the completed feature again without a new commit or review.

## R12 publication and upgrades

- [x] Keep both local installs when the version is missing or the remote tag points to the wrong commit.
- [x] Verify the registry source after a partial upgrade, even when both builds have the same version and contents.
- [x] Check a manual publication after a lost response. Avoid a duplicate attempt.
- [x] Run the regression suite on both CLIs.

[Upstream's release workflow](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/.github/workflows/release.yml) checks the source branch, stamps the version, and tags the release commit. Its publication steps target the extension itself. The [Crossrepo command](commands/speckit.crossrepo.release.md) follows the consuming project's release instructions. The agent checks the merge, monitors CI or runs authorized manual steps, and upgrades consumers.

The [helper](scripts/python/release.py) uses [upstream's verification runner](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/verification.py#L94-L164) directly. Separate release checks preserve the local checks that ran during convergence. The helper distinguishes the successful post-hook from the pre-hook and checks the reviewed files again. It checks the remote tag when required and runs the project's registry check before and after the upgrades. The agent identifies the importers. The helper rejects changes to that list, the version, or the check commands between stages.

The [regression tests](tests/test_release.py) use disposable Git remotes and a directory as the registry. They cover missing and moved tags, annotated tags, a missing version, stale convergence, and changes to the consumer list. Verification fails on a local override, a different version, or a failed consumer check. The tests include the central repository and a consumer without an implementation task.

I ran the installed command as the Codex coordinator with the corrected R10 adapters in a fresh workspace. I checked five inputs and ran both convergence hooks. I simulated the review and CI job with a local Git merge and a registry on loopback. The first registry request returned 404. Both consumers kept the local tarball. I then packed the merged library and made it available as `@demo/contract@1.2.0`.

The two tarballs had identical bytes. After the frontend upgrade, my first fixture check mistook the end of pnpm's `excludeLinksFromLockfile` key for a local dependency. I corrected the check and repeated availability verification. The frontend passed and the backend failed on its local source. After the backend upgrade, the checks passed in both consumers. I independently checked both lockfiles, installed code, and adapter results. The registry log showed one tarball download. pnpm reused the cached package for the second install.

In a separate manual trial, a test command wrote the package and reported a lost response. I checked the job log and package contents before upgrading the simulated consumers. The log showed one publication attempt. No person intervened in either trial. Neither trial used a live CI service, production registry, or browser. The adapter change had no UI.

`scripts/dev/check.sh all -q --tb=short` passed lint, type checks, and 35 tests with Spec Kit 1.4.8. All 35 tests passed with the 1.5.1 CLI too. Additional checks in the manual trial rejected duplicate and unknown consumers, incomplete tag arguments, and changes to the package, version, or check command.

## R11 commits and reviews

- [x] Stop when a remote advances after approval. Preserve staged and unstaged work.
- [x] Separate commit and push permissions. Retry an unchanged commit after a hook failure.
- [x] Recover a review after a timeout. Check feedback, approval, and CI before a separate merge.
- [x] Run the regression suite on both CLIs.

[Upstream's orchestrator](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit-multirepo-orchestrate.md#L154-L161) suggests opening member pull requests after verification. The [central review command](commands/speckit.crossrepo.review.md) follows the project's delivery order and uses its Git host tools. It adapts the remote lookup and duplicate search from Spec Kit's `speckit.github.taskstoissues` command.

The [Git helper](scripts/python/review.py) reuses the preparation command's checkout and remote checks. Spec Kit's `speckit.git.commit` inspects the diff and accepts a message file. Its automatic staging can include unrelated work. Crossrepo commits only the reviewed index. The agent checks permission for each action. The helper detects changes to the proposal between preview and execution.

The [Git tests](tests/test_review.py) use disposable remotes. They cover changes to the remote feature branch and target, a changed index or message, and a failed commit hook. They also check shared checkouts, unrelated edits, push destinations, and the first push.

I ran the installed command as the Codex coordinator with local Git remotes and a simulated review CLI. I supplied separate test permissions for the backend commit, push, review creation, and merge. The backend change left an unrelated file untouched. The CLI timed out after creating the review. A second lookup found the feedback and pending checks. The log showed one creation request.

The review stayed open when the simulated reviewer approved the change but CI failed. Once CI passed, I checked the head, requested the merge, and verified the resulting target revision. No person intervened. This trial used the implementing agent. It did not exercise a live Git host, branch protection, or notifications. Review tracking lasts for the session. R14 covers transfer to another session.

`scripts/dev/check.sh all -q --tb=short` passed lint, type checks, and 33 tests with Spec Kit 1.4.8. All 33 tests passed with the 1.5.1 CLI too. After clarifying the push and lookup instructions, I checked both installed skills and reran the six review tests on each CLI. All passed.

## R10 convergence

- [x] Verify the full central checklist, assignments, and local builds before the native assessment.
- [x] Block release when the assessment appends work despite passing member checks.
- [x] Route the finding through the iteration command and repeat convergence against the same local build.

[Upstream recommends repeating convergence](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/README.md#L650-L659) after implementation. [Spec Kit's command](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/templates/commands/converge.md#L60-L82) requires a previous `speckit-implement` pass. The coordinator runs the final implementation checks once the central checklist is complete. Spec Kit owns the assessment and appends any findings.

The [pre-hook](commands/speckit.crossrepo.before-converge.md) and [post-hook](commands/speckit.crossrepo.after-converge.md) reuse upstream external verification without worker dispatch. The [helper](scripts/python/convergence.py) compares the feature artifacts, workspace, and member task files across the two hooks. It checks the full list of participating members, including the local install check. The agent supplies the native outcome and checks for changes to application code. The result applies to the current review in the current session.

In the disposable trial, I introduced a regression after the implementation checks. The backend returned an empty label for an empty string. Both consumer tests covered two spaces and missed this case. A fresh Codex coordinator followed the installed `speckit-converge` command, inspected the code, and reproduced the defect. It appended `T004` for `FR-002` and invoked the post-hook. The hook reported the open ID and blocked release. The coordinator stopped without editing application code.

I authorized the correction separately. The coordinator invoked the installed iteration command. Only the fake backend CLI worker ran. The coordinator repeated the implementation checks and native assessment. Both hooks verified the library, the two local installs, and both consumers. The central checklist stayed byte-for-byte unchanged during the second assessment.

No person intervened. Independent checks confirmed the single worker call, unchanged tests, matching local builds, and expected adapter results for five inputs. The trial covered a command-line adapter change. Browser validation ran in R09. The coordinator enforces the release prerequisite. Git host controls and publication remain outside this milestone.

The [regression tests](tests/test_convergence.py) cover open central and member tasks, held and omitted members, disabled hooks, changed review inputs, stale installs, and both native outcomes. `scripts/dev/check.sh all -q` passed lint, type checks, and 27 tests with Spec Kit 1.4.8. All 27 tests passed with the 1.5.1 CLI too.

## R09 local dependencies and validation

- [x] Reject missing and stale local installs before dispatch in both worker modes.
- [x] Check a consumer without an implementation task. Keep manual validation open when automated checks pass.
- [x] Compare the browser and API results before and after the second refresh.

The [iteration helper](scripts/python/iterate.py) uses [upstream verification-only members](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/README.md#L481-L502) and the existing dependency order. R08 deferred all such checks until the last wave. R09 runs prerequisites before handing out assignments and repeats them during verification. The project supplies refresh commands and evidence for each install. The extension requires no package manager or browser driver.

The [regression tests](tests/test_iterate.py) first reproduced dispatch with both packages missing. Omitting the install check from the selection also put the producer and consumers in the same wave. The helper now rejects an omitted direct dependency with a verification-only task file. Projects must still declare the dependency and supply the checks.

This Codex session followed the installed command with fake CLI workers in four disposable repositories. Both builds of `@demo/contract` reported `0.0.1`. After the first refresh, the [browser fixture](tests/fixtures/profile.cjs) and the API returned `Ana` for a padded name and an empty string for two spaces. Both consumer tests failed.

After the library correction, I deliberately updated only the frontend. The install check identified the stale backend and stopped dispatch. I installed the same corrected archive there and retried with the existing approval. The installed files matched the producer byte for byte. All three member checks passed without another worker launch.

After restart, the browser and API returned `Ana` and `Guest` for the same inputs. I recorded the result in the manual task and left the next story open. No person intervened. The test application needed permission to listen on loopback. The browser trial ran separately from pytest. The suite checks the fixture syntax and the workflow's response to a failing integration command.

`scripts/dev/check.sh all -q` passed lint, type checks, and 25 tests with Spec Kit 1.4.8. All 25 tests passed with the 1.5.1 CLI too.

## R08 iterative implementation

- [x] Generate an ordinary Spec Kit checklist and assign only the selected tasks.
- [x] Run independent consumers in parallel. Return a failing case to the library and repeat verification.
- [x] Preserve completed work and reuse approval on unchanged retries. Reject a changed selection or check under the old approval.

The [iteration command](commands/speckit.crossrepo.iterate.md) follows Joao Victor's [subagent procedure](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit-multirepo-orchestrate.md). The [companion workflow](workflow/crossrepo/workflow.yml) exposes the upstream step's member list and allows two concurrent CLI workers. The [helper](scripts/python/iterate.py) uses the installed step's workspace, task, and verification code. The upstream files stay unchanged.

The coordinator selects existing task IDs. This keeps future work in the central checklist and avoids a second task format. The preview lists the assignments, commands, and remaining waves. Its checksum detects changes to the selection. The coordinator retains the developer's authorization in the session. Both local workflow gates require advance authorization. Cross-session transfer belongs to R14.

A fresh Codex coordinator followed the installed impact and task commands. It spotted a conflict during planning. The plan required an initial trim operation, but both consumer tests expected `Guest` for blank input. The trial retained that conflict and authorized the first story and one corrective task. The coordinator generated the [checklist](tests/fixtures/display-names.md) before dispatch.

Six fresh host workers ran across four waves. Both consumers failed in parallel and left their member tasks open. The coordinator kept `T001` complete and added `T005` for the library. After the second refresh, two consumer workers verified the existing code in parallel. All three member checks passed. The second story, `T004`, stayed open and unassigned.

No person directed the recovery. The sandbox blocked pnpm's store lock. Both offline refreshes used approved retries outside the sandbox. Independent checks confirmed that both installed copies matched the corrected source. The original tests stayed unchanged. Empty, whitespace-only, padded, and unpadded names passed. The trial had no browser page. The upstream report shows the last verification run and omits the host worker history.

The [regression tests](tests/test_iterate.py) also cover workers that mark assignments before verification fails. Once both installations match, the precheck skips those workers. Tests cover an interrupted assignment, a verification-only member, and changes to checks. The trial exposed an incomplete preview and duplicate phase headings on correction. The tests cover both fixes.

`scripts/dev/check.sh all -q` passed lint, type checks, and 24 tests with Spec Kit 1.4.8. All 24 tests passed with the 1.5.1 CLI too. After reinstallation in a copy of the trial, the preview recognized the completed story and selected only the library for `T004`.

## R07 change impact and planning

- [x] Register one mandatory `after_plan` hook. Keep upstream's task split disabled.
- [x] Trace a field through the contract, handler, gateway filter, browser validator, and mock before any task files exist.
- [x] Check that four upstream workers can read the shared plan, central guidance, local instructions, and their own constitution bundles.

The [impact command](commands/speckit.crossrepo.impact.md) follows the [upstream domain scan](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.domain.md) and [ownership rules](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.tasks.md#L28-L45). Spec Kit's plan command supports `after_plan`. At that point the upstream readiness report lists all members, even when no member has tasks and the wave list is empty.

The [upstream worker](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.implement.md#L80-L92) already reads the plan and the constitution bundle. The bundle omits central agent instructions, guides, and skills. The plan carries the applicable rules and paths so workers can find those sources in another clone.

This Codex session followed the installed hook in a disposable workspace. The [example plan](tests/golden/impact/plan.md) identifies a gateway filter that would drop the field and a client that validates responses without importing the contract. It separates the mock change and keeps the verification member distinct from the contract owner. No person intervened. No worker ran during planning.

The [regression tests](tests/test_impact.py) check hook registration, planning inputs, missing rules, and worker access to the saved plan. They do not generate the assessment. This session knew the fixture. A fresh coordinator still needs to demonstrate discovery and task generation during the R08 trial.

`scripts/dev/check.sh all -q` passed lint, type checks, and 21 tests. All 21 passed with the 1.5.1 CLI too. The Bash and Python prerequisite commands ran successfully. The PowerShell command rendered correctly, but PowerShell was unavailable.

## R06 feature branches

- [x] Reject a collision on the last member's remote before switching any branch. Check local names and conflicting branch prefixes too.
- [x] Check inactive bases for unpushed commits and divergence. Fast-forward bases and verify each revision before creating branches.
- [x] Test shared checkouts, member overrides, remote-only bases, new collisions during setup, and partial failure.
- [x] Follow the installed command through dependency installation in four disposable checkouts.

The [configuration template](config-template.yml) follows the [upstream extension manifest](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/extension.yml#L40-L44). The [installation test](tests/test_install_sh.py) verifies that project settings survive reinstallation.

Spec Kit 1.4.8's `create_new_feature_branch.py` checks remote names and creates one branch. The [Crossrepo script](scripts/python/prepare.py) separates those operations across the workspace. It checks every configured remote before switching bases and again before creating branches. A change to the central workspace or base settings during the update stops setup. The script reports partial progress and leaves existing work in place.

The [Git tests](tests/test_prepare.py) first reproduced a false success for an occupied name on the last remote. A Git hook then reproduced a failure after switching branches. The report now includes the actual branch and the last verified stage for each checkout.

This Codex session followed the [installed command](commands/speckit.crossrepo.prepare.md) without human intervention. Each base was one commit behind. The library used `stable` and the other three repositories used `main`. All four switched to `feat/123/new-widget` at their remote base revisions. The agent ran the project's offline pnpm install in each checkout and verified the installed package, revision, and clean working tree.

`scripts/dev/check.sh all -q` passed lint, type checks, and 19 tests. The same 19 tests passed with the 1.5.1 CLI. The trial used local remotes and no competing `before_specify` hook. Before testing the full feature lifecycle, check whether `speckit.git.feature` would create a second central branch.

## R05 workspace preparation

- [x] Check the central repository and every member. Group members by checkout and identify missing clones inside a parent repository.
- [x] Report staged, unstaged, and untracked files alongside unpushed commits and divergence. Stop if Git cannot verify a branch.
- [x] Test against local remotes that advance independently. Verify that the check preserves refs and pending changes.

The [prepare command](commands/speckit.crossrepo.prepare.md) runs separately because the upstream readiness workflow writes a run record in the central checkout. The [Git check](scripts/python/prepare.py) verifies the installed dependency before loading upstream's workspace parser. It follows the [upstream checkout lookup](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/bootstrap.py#L269-L293) and the remote lookup in Spec Kit 1.4.8's `create_new_feature_branch.py`.

The check queries each current branch's configured remote. It can fetch objects without moving refs. A clean branch that only trails its upstream passes because branch setup can fast-forward it. R06 still needs to check the designated bases and feature branch names before making changes.

The [Git tests](tests/test_prepare.py) first failed without the command. A separate test then exposed a false success for an empty member directory inside the central checkout. A path with a clone URL now requires its own checkout. Members without a URL can still share a repository or use its subdirectories.

`scripts/dev/check.sh all -q` passed lint, type checks, and all 12 tests. The same 12 tests passed with the 1.5.1 CLI. Both runs used the pinned upstream commit and local Git remotes.

This Codex session followed the installed instructions in the disposable workspace. The report listed central edits, an untracked file and an unpushed library commit, a diverged frontend, and a missing backend. The session stopped without repairs or worker dispatch. No person intervened. The trial did not exercise authentication with a hosted remote.

## R04 test workspace

- [x] Share the R03 repository setup between the regression tests and the [sandbox](scripts/dev/sandbox.py).
- [x] Verify that the corrected package reaches both consumers without a version change.
- [x] Compare the run with [saved evidence](tests/golden/sandbox/local-package.json). Reject existing output directories and paths inside this checkout.

The R03 test already exercised the correction. R04 follows the [upstream sandbox](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/scripts/dev/sandbox.py) so a developer can inspect the repositories after a run. The Crossrepo scenario records each refresh because the final report alone cannot show when the backend used the stale build.

`scripts/dev/check.sh sandbox run local-package` reproduced both initial failures and the stale backend. Both consumers passed after the second refresh. The next task stayed open. The [sandbox test](tests/test_sandbox.py) compared both installed modules with the corrected archive and ran the member checks again.

Lint and type checks passed. All nine tests passed with both CLI versions and a local copy of the pinned upstream commit. The scenario uses fake workers and offline pnpm installs. It adds no installed commands. Browser validation remains in R09.

## R03 integration baseline

- [x] Pin upstream at [`edb9ade`](https://github.com/joaopaschuino/speckit-multirepo/commit/edb9ade579dbe9c79585122aedbd9b617be4106c). Credit Joao Victor and retain the upstream license.
- [x] Install both roles in separate Spec Kit projects. Reject an active split hook before installing central components.
- [x] Detect missing or changed workflow files and missing registrations. Verify that reinstallation restores the pinned files.
- [x] Reproduce the upstream [happy scenario](tests/test_e2e_workflow.py) and the [local package trial](tests/test_sandbox.py).
- [x] Test the installed readiness command with Codex in a disposable workspace.

The [installer](install.sh) follows upstream's development installation procedure. It selects the central components individually to preserve the feature checklist. The [dependency check](scripts/python/check.py) compares file checksums because the stable and development steps share a version. The check runs before the readiness workflow. Invoking upstream directly bypasses it.

`scripts/dev/check.sh all -q` passed lint, type checks, and seven tests on Spec Kit 1.4.8. The same seven tests passed with the 1.5.1 CLI. They used a local Git repository containing the pinned commit. A separate install fetched the commit from GitHub.

The Codex session followed the installed command without human intervention. It reported the missing client and listed only the producer. After client installation, the check reported both members in dependency order. Neither run dispatched a worker.

The package trial uses real offline pnpm installs and fake workers. Only the test assigns tasks and updates the checklist. The test detected a stale backend and verified both clients after the second install. It left the next increment open. The installed command has no dependency on the trial's member names, package manager, or checklist format.

## R02 assessment checklist

- [x] Record the upstream tag, commit, and supported Spec Kit version.
- [x] Trace installation, registration, hooks, and workflow execution.
- [x] Trace task distribution, agent dispatch, verification, and recovery.
- [x] Identify the upstream test commands, fixtures, and examples to reuse.
- [x] Compare the workflow with the [open decisions](docs/requirements.md#open-decisions). Identify what can stay unchanged and what needs evidence from an experiment.
- [x] Test whether a separate extension can use the latest upstream workflows and step without a fork.
- [x] Test whether upstream workers can revisit the library after consumer checks fail and leave future tasks open.
- [x] Exercise a disposable companion with local package installs and automatic checklist updates.
- [x] Repeat the trial with a fresh coordinator that has no prior knowledge of the defect.
- [x] Review the proposed changes with the developer and update the roadmap.

### Stable release baseline

The first assessment used Joao Victor's [`speckit-multirepo` v1.2.0](https://github.com/joaopaschuino/speckit-multirepo/releases/tag/v1.2.0), commit `1d4fe1be9e0fc556a8ea25add5985589116fa4fc`. The [manifest](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/extension.yml#L13-L53) requires Spec Kit 1.1.0 or later. The [development dependencies](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/pyproject.toml#L5-L18) pin `specify-cli` 1.4.8. The tests below used that version with Python 3.12.3.

The stable release uses headless command-line agents. Upstream's [v1.3.0-beta.6 workflow](https://github.com/joaopaschuino/speckit-multirepo/blob/72482b567db0bb0e6b6651ef13d4df78a397a902/workflow/multirepo/workflow.yml#L21-L32) also lets a caller dispatch agents and request checks by wave.

### How the release works

1. The [installer](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/install.sh#L161-L202) registers the extension in both roles. Members get a governance note. The central repository also gets a Python workflow step and three workflows for bootstrap, readiness, and implementation.
2. The mandatory `after_tasks` hook invokes the [task prompt](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit.multirepo.tasks.md#L37-L48). The agent assigns tasks, preserves their IDs and phases, and writes member files. The [root task list](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit.multirepo.tasks.md#L91-L110) becomes a status table with central work listed separately.
3. The [main workflow](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/workflow/multirepo/workflow.yml#L42-L64) asks for confirmation, runs the step, then requests review of the verification report. The [step](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/__init__.py#L586-L602) normally selects members by task file. It schedules them in [dependency waves](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/workspace.py#L395-L453). The [default concurrency](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/settings.py#L100-L112) is one.
4. Each [worker](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit.multirepo.implement.md#L94-L114) receives its task file and constitution bundle. It edits its repository and checks off tasks centrally. The [step](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/__init__.py#L807-L912) runs the listed checks and can retry the same member with feedback. Without checks, dispatch can complete without verification.
5. After a failure, [resume](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_e2e_workflow.py#L112-L175) reruns the step. It rechecks completed members that have checks and skips dispatch if they pass. The [chat command](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit-multirepo-orchestrate.md#L159-L167) reports results and leaves pull requests to the developer.

### Test results

Run [`scripts/dev/check.sh all -q -rs`](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/check.sh#L23-L54) with upstream tags available. A shallow clone missed the [v0.8.0 upgrade fixture](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_install_sh.py#L153-L162) and a release tag. Fetching the tags resolved those issues.

The remaining failure was [the release preparation test](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_release_script.py#L16-L43). It copies the released changelog, whose [unreleased section](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/CHANGELOG.md#L8-L10) is empty. The [release script](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/release.py#L102-L110) rejects empty notes. In a separate clone, adding one test note under `Unreleased` made all 270 tests pass.

Use [`scripts/dev/check.sh sandbox list`](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/sandbox.py#L60-L109) to find scenarios. The [end-to-end tests](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_e2e_workflow.py#L26-L110) use the real CLI and a [fake agent](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/fixtures/fake-agent.sh). The [sandbox tests](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_sandbox.py#L26-L42) compare results with saved JSON. These tests exercise dispatch and recovery. The stable release tests used no real agent.

### Experiment with a second iteration

[Spec Kit 1.4.8 convergence](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/templates/commands/converge.md#L60-L82) appends work to the root `tasks.md`. The extension registers only `after_tasks`. To isolate dispatch behavior, I simulated a convergence finding in the [`happy` sandbox](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/sandbox.py#L117-L164). I reran the workflow after each edit without repeating the split.

| Edit after the initial run | Agent calls |
| --- | --- |
| Append an open task only to the root file | None. Both members passed verification. |
| Add an open task to the producer file | Only `s3` ran. |
| Add an open task to the consumer file | Only `lambda` ran. |

All three runs completed. The root task stayed open. A passing member report cannot establish feature convergence.

### Dependency investigation

The second assessment used [`develop` at `edb9ade`](https://github.com/joaopaschuino/speckit-multirepo/commit/edb9ade579dbe9c79585122aedbd9b617be4106c). Pin `edb9ade579dbe9c79585122aedbd9b617be4106c` for the next trial. Its only difference from `v1.3.0-beta.6` is the version in `extension.yml`.

Both revisions passed lint and type checks. With the locked CLI, `scripts/dev/check.sh all -q -rs` passed all 292 tests on `develop`. On the beta tag, 286 passed and six release tests failed. Those tests expect a stable version. All nine [external dispatch cases](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/tests/test_e2e_workflow.py#L468-L716) passed.

The following trials used disposable workspaces, a minimal companion extension, and the real CLI on both 1.4.8 and 1.5.1. The fixture used a local JSON contract and two Python clients. It did not exercise a package manager or browser.

#### Installation and hooks

Both command packs installed together. A separately named workflow used the unchanged [`multirepo-implement` step](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/README.md#L354-L375). The companion registered `after_tasks` and `after_converge` hooks. Reinstallation changed the order of entries in the configuration file. The [hook executor](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/src/specify_cli/extensions/__init__.py#L6273-L6288) sorts by priority, but the [agent prompt](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/templates/commands/tasks.md#L96-L120) reads the file directly.

Disabling the upstream split hook preserved verification. Reinstalling upstream enabled the hook again. The second installation used [upstream's separate step and workflow commands](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/install.sh#L161-L169) without the central command pack. In that setup, bootstrap in dry-run mode, readiness checks, and verification all worked. This choice omits upstream's central chat commands, including workspace discovery and automatic task splitting. It also leaves the central agent responsible for applying shared instructions.

#### Iterations and convergence

1. With two phases in one member file, the [step](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/__init__.py#L1128-L1157) reported `incomplete` after phase one. Limiting verification to the first wave did not limit the tasks within a member.
2. A companion workflow selected only `repos: [contract-check]` using upstream's [verification-only member](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/README.md#L481-L502). It passed with future work open. It failed on a wrong field type, then failed on a stale client copy. After both clients received the fix, the contract check passed. Full verification passed after all member tasks closed.
3. With the split enabled, a simulated convergence task in the root file triggered no dispatch. Moving the task to the frontend file triggered only the frontend fake agent. That manual move left prior checkboxes and checks intact. Automatic reconciliation remains unproven.
4. With one central task list and only verification commands in the member files, the upstream workflow checked all members. The central list stayed byte-for-byte identical. This also worked in plain member directories without Spec Kit. These checks do not dispatch workers or establish that central tasks are complete.

The [core convergence prompt](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/templates/commands/converge.md#L60-L82) expects a complete root task list after core implementation. In a guided exercise, the investigating agent followed the installed prompts and scripts with one list. After five tasks, the agent introduced a regression and compared both clients with the specification. A valid sample passed the contract check, but the backend accepted a numeric label. The agent appended `T006`, corrected the backend, and verified that both clients rejected numbers. A second review left the task file unchanged.

This was a scripted walkthrough. The investigating agent knew the injected fault and controlled the task edits. The trial does not establish that a fresh agent will detect the fault, invoke the [post-convergence hook](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/templates/commands/converge.md#L244-L277), or stop between iterations without help.

#### Worker dispatch in short iterations

The [worker prompt](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.implement.md#L65-L119) gives each worker the shared specification, plan, applicable rules, and one member task file. It directs the worker to execute every phase in that file. The [step settings](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/settings.py#L99-L117) let the caller select repositories. They provide no task ID or task phase filter.

On both CLI versions, a fake worker checked off a future task when its file included the next phase. Later trials kept future tasks in the root checklist. A test workflow passed `repos` and `max_concurrency: 2` to the unchanged step. The step launched both consumer CLIs in one wave. A separate run selected only the library for a correction. Refreshing only the frontend left the backend check failing. Refreshing both let the full workflow pass.

The stock workflow also worked with [`ready: false`](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/__init__.py#L686-L713) in both consumer files. The run succeeded with only the library verified. A successful run can omit required members.

On Spec Kit 1.4.8, the coordinator used upstream's [external dispatch procedure](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit-multirepo-orchestrate.md#L88-L119). Upstream prepared the rules, determined which members to skip, and ran the checks. The host launched four subagents with separate contexts. Each used the installed upstream worker instructions in its member directory. The trial kept the full root checklist and omitted upstream's status table.

1. The library worker wrote a label with the requested spaces. Its type check passed.
2. The coordinator copied the local JSON file to both consumers and launched their workers in parallel. Both implemented their tasks and checked them off. Both reported that the label failed the whitespace check. Upstream confirmed both failures. The coordinator left both root tasks open.
3. The coordinator held both consumers and appended a correction to the library file. A fresh library worker removed the spaces and preserved the earlier checkbox.
4. The coordinator refreshed both copies and lifted the holds. Upstream [rechecked completed work](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/__init__.py#L1062-L1082) and skipped both consumer launches. All three checks passed. The coordinator updated the root checklist. The next increment stayed open.

No human intervened. The coordinator knew the fault and controlled the task files, dispatch, and local copies. The trial used separate directories without Git history. It did not test automatic coordination, package installation, browser checks, or convergence.

#### Disposable companion

The trial installed a central `speckit.crossrepo.iterate` command, the upstream step, and the upstream workflows without the central split hook. Each member used the upstream installation. A copy of the implementation workflow exposed `repos` and set `max_concurrency` to two. The step stayed unchanged.

The companion read numbered increments and member tags from a prepared checklist. It used the readiness workflow to select the next dependency wave. A project script ran `pnpm pack`, installed the tarball offline in both consumers, and compared each installed module with the library source.

On Spec Kit 1.4.8, the host launched a library worker and then two consumer workers in parallel. Both consumers checked off their tasks but reported that a blank name produced an empty label. Their tests expected `Guest`. The companion kept both root tasks open after verification failed.

The coordinator added a corrective task to the root checklist. A fresh library worker fixed the defect. The companion reinstalled the package at the same version. Both consumers passed the upstream precheck without another worker launch. After all three members passed verification, the companion closed the consumer tasks and left the next increment untouched.

The automated tests also withheld the backend refresh, held a member, omitted verification commands, and left a task unchecked. Each case blocked completion. Repeating the completed increment dispatched no workers.

No human intervened. The first coordinator knew the fixture and followed the installed command. The fixture's checklist format and two waves remain trial assumptions.

#### Fresh coordinator trial

A new coordinator received the installed command and a request to complete increment 1 in fresh repositories. It had no conversation history or description of the fault. The command allowed one corrective library task if verification exposed a library defect.

The coordinator dispatched a library worker, then the frontend and backend workers in parallel. Both consumers traced the blank label to the library. Both marked their tasks complete. The workflow recorded two failures and kept the central tasks open.

Without further guidance, the coordinator added `T005` and dispatched a fresh library worker. The companion refreshed both installations. Both consumers passed the precheck without another dispatch. Full verification passed for all three members. The coordinator stopped with `T004` open in increment 2.

Independent checks confirmed that both installed modules matched the corrected build at version `0.0.1`. The original checks passed, as did extra cases for empty, whitespace-only, padded, and unpadded names. The tests, project rules, and companion command stayed unchanged.

This run tested recovery from a defect that existing tests exposed. It did not test discovery of an untested requirement, task generation, browser validation, or convergence.

#### Upgrades

Both CLIs installed the companion without upstream, even when the test manifest requested `multirepo>=99.0.0` under `requires.extensions`. Updating only the extension left the stable step in place. The stable and development revisions both report extension version `1.2.0` and step version `1.0.1`. A version string alone cannot establish compatibility.

Pin the source commit because [upstream deletes older beta tags](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/.github/workflows/prerelease.yml#L72-L82). Update the step and workflows together. Before changing the pin, review upstream changes and repeat the clean install, upgrade, iteration, and convergence checks. Prefer an upstream fix over maintaining a local patch.

### Accepted scope after R02

Test a companion extension with the upstream step and workflows in the central repository and the upstream worker command in each member. Keep upstream source outside this repository. Credit upstream and follow its test conventions.

The proposed change to [upstream task distribution](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.tasks.md#L91-L110) preserves the full root checklist for Spec Kit. Append only current assignments to member files. Preserve task IDs, completed work, and verification commands. Check the expected members and verification results before marking root tasks complete. Test reconciliation with tasks generated by Spec Kit.

- **R03 and R04.** Turn the installation, dispatch, and verification trials into repeatable tests. Detect a missing or stale step before dispatch. Check for an existing split hook and report the conflict without changing the team's configuration.
- **R05 and R06.** Add Git checks before branch changes. Check each physical checkout once, even when a verification member shares its path.
- **R07 through R10.** Repeat the fresh coordinator trial with tasks generated by Spec Kit. Verify both local installs and repeat browser validation. Check that convergence findings reach workers and that open central tasks block release.
- **R11 through R13.** Keep approval rules and publication commands in project instructions. Test the required merge order and registry checks separately from member verification. Resolve whether handoff needs draft pull requests before convergence.
- **R14.** Test transfer between clones without force pushes. Compare temporary branches and exported stashes against the team's Git versions. Verify revision recovery without central commit hashes, interrupted pickup, and two competing claims. No transfer or ownership mechanism has been selected.
