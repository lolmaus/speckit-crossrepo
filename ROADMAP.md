# Roadmap for `speckit-crossrepo`

The [requirements](docs/requirements.md) define the extension's behavior. The [development instructions](AGENTS.md) describe how to work on it across sessions.

## Current work

**R02 awaits developer review.** The [assessment](#r02-assessment-checklist) covers the stable release and its tests. The upstream checkout and all test workspaces stayed outside this repository.

On the unmodified release, lint and type checks passed. One release test failed and 269 tests passed. A separate experiment showed that a workflow can report success while a central convergence task remains open.

Next, review the [proposed changes](#proposed-changes) with the developer. Record the decision here before starting R03. No upstream code has been imported.

## Milestones

Keep milestone IDs stable. The order after R02 is provisional. Revise dependencies if the upstream assessment changes the plan.

Use `Planned`, `In progress`, `Blocked`, `Awaiting review`, `Done`, or `Deferred`. Record the reason for a blocked or deferred milestone. Add a short checklist only for the work at hand.

### Establish the baseline

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R00 | Requirements | None | Done | The [requirements](docs/requirements.md) cover the reference workflow, constraints, and open decisions. |
| R01 | Development workflow | R00 | Done | A fresh session can find the rules, current state, and next action in this checkout. |
| R02 | Upstream assessment | R01 | Awaiting review | The developer has reviewed the proposed changes against a pinned release and its tests. |
| R03 | Import and rename | R02 | Planned | The renamed extension installs, passes inherited tests, and reproduces the upstream example. The README credits upstream and explains reuse. |
| R04 | Test workspace | R03 | Planned | A disposable central repository, library, frontend, and backend reproduce a local library change in both consumers. |

### Develop a feature across repositories

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R05 | Workspace preparation | R04 | Planned | Checks identify missing repositories, local work, unpushed commits, and divergence before switching branches. |
| R06 | Feature branches | R05 | Planned | All repositories start on the intended branches from current bases. A name collision stops setup before branch creation. |
| R07 | Change impact and planning | R04 | Planned | The plan accounts for the contract, backend, gateway, frontend, and mocks. Each agent receives the applicable rules. |
| R08 | Iterative implementation | R06, R07 | Planned | A failing consumer test can send the agent back to the library. Independent tasks can run in parallel. Recovery preserves completed work and approvals. |
| R09 | Local dependencies and validation | R08 | Planned | Both consumers use the revised local build after a second iteration. Tests and browser checks establish the result. |
| R10 | Convergence | R09 | Planned | Convergence runs against the local library. Unresolved findings prevent the release process from starting. |

### Deliver and resume work

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R11 | Commits and reviews | R06 | Planned | The agent checks remote changes, follows approval rules, and tracks pushes, reviews, checks, and merges. |
| R12 | Publication and upgrades | R10, R11 | Planned | Consumers wait for the expected release. They replace local overrides with the same published version and pass verification. |
| R13 | Feature completion | R12 | Planned | Both consumer changes merge before the central review begins. The central merge completes the feature. |
| R14 | Handoff and pickup | R08, R11 | Planned | A fresh session on another clone restores unfinished work and context. Only one session can claim the feature. |

### Validate and prepare for publication

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R15 | Reference project validation | R13, R14 | Planned | Real agents complete the workflow in an isolated copy of `lib-ai-speckit`. Checks include interruption during development and delivery. |
| R16 | Catalog readiness | R15 | Planned | Another team can install and exercise the documented example. The package meets the current Spec Kit catalog requirements. |

## R02 assessment checklist

- [x] Record the upstream tag, commit, and supported Spec Kit version.
- [x] Trace installation, registration, hooks, and workflow execution.
- [x] Trace task distribution, agent dispatch, verification, and recovery.
- [x] Identify the upstream test commands, fixtures, and examples to reuse.
- [x] Compare the workflow with the [open decisions](docs/requirements.md#open-decisions). Identify what can stay unchanged and what needs evidence from an experiment.
- [ ] Review the proposed changes with the developer and update the roadmap.

### Baseline

Use Joao Victor's [`speckit-multirepo` v1.2.0](https://github.com/joaopaschuino/speckit-multirepo/releases/tag/v1.2.0), commit `1d4fe1be9e0fc556a8ea25add5985589116fa4fc`. The [manifest](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/extension.yml#L13-L53) requires Spec Kit 1.1.0 or later. The [development dependencies](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/pyproject.toml#L5-L18) pin `specify-cli` 1.4.8. The tests below used that version with Python 3.12.3.

The stable release uses headless command-line agents. Upstream's [v1.3.0-beta.6 workflow](https://github.com/joaopaschuino/speckit-multirepo/blob/72482b567db0bb0e6b6651ef13d4df78a397a902/workflow/multirepo/workflow.yml#L21-L32) also lets a caller dispatch agents and request checks by wave. Revisit that example in R08 if the stable workflow cannot coordinate iterations. The beta was not tested.

### How the release works

1. The [installer](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/install.sh#L161-L202) registers the extension in both roles. Members get a governance note. The central repository also gets a Python workflow step and three workflows for bootstrap, readiness, and implementation.
2. The mandatory `after_tasks` hook invokes the [task prompt](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit.multirepo.tasks.md#L37-L48). The agent assigns tasks, preserves their IDs and phases, and writes member files. The [root task list](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit.multirepo.tasks.md#L91-L110) becomes a status table with central work listed separately.
3. The [main workflow](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/workflow/multirepo/workflow.yml#L42-L64) asks for confirmation, runs the step, then requests review of the verification report. The [step](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/__init__.py#L586-L602) normally selects members by task file. It schedules them in [dependency waves](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/workspace.py#L395-L453). The [default concurrency](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/settings.py#L100-L112) is one.
4. Each [worker](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit.multirepo.implement.md#L94-L114) receives its task file and constitution bundle. It edits its repository and checks off tasks centrally. The [step](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/__init__.py#L807-L912) runs the listed checks and can retry the same member with feedback. Without checks, dispatch can complete without verification.
5. After a failure, [resume](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_e2e_workflow.py#L112-L175) reruns the step. It rechecks completed members that have checks and skips dispatch if they pass. The [chat command](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit-multirepo-orchestrate.md#L159-L167) reports results and leaves pull requests to the developer.

### Test results

Run [`scripts/dev/check.sh all -q -rs`](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/check.sh#L23-L54) with upstream tags available. A shallow clone missed the [v0.8.0 upgrade fixture](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_install_sh.py#L153-L162) and a release tag. Fetching the tags resolved those issues.

The remaining failure was [the release preparation test](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_release_script.py#L16-L43). It copies the released changelog, whose [unreleased section](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/CHANGELOG.md#L8-L10) is empty. The [release script](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/release.py#L102-L110) rejects empty notes. In a separate clone, adding one test note under `Unreleased` made all 270 tests pass. Give the positive test its own sample note in R03. Keep the empty input test.

Use [`scripts/dev/check.sh sandbox list`](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/sandbox.py#L60-L109) to find scenarios. The [end-to-end tests](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_e2e_workflow.py#L26-L110) use the real CLI and a [fake agent](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/fixtures/fake-agent.sh). The [sandbox tests](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/tests/test_sandbox.py#L26-L42) compare results with saved JSON. These tests exercise dispatch and recovery. No real agent interpreted the prompts during R02.

### Experiment with a second iteration

[Spec Kit 1.4.8 convergence](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/templates/commands/converge.md#L60-L82) appends work to the root `tasks.md`. The extension registers only `after_tasks`. To isolate dispatch behavior, I simulated a convergence finding in the [`happy` sandbox](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/scripts/dev/sandbox.py#L117-L164). I reran the workflow after each edit without repeating the split.

| Edit after the initial run | Agent calls |
| --- | --- |
| Append an open task only to the root file | None. Both members passed verification. |
| Add an open task to the producer file | Only `s3` ran. |
| Add an open task to the consumer file | Only `lambda` ran. |

All three runs completed. The root task stayed open. A passing member report cannot establish feature convergence.

Spec Kit 1.4.8 has an [`after_converge` hook](https://github.com/github/spec-kit/blob/4ffb98d96e958f51492544e31a6edeee2f029cfd/templates/commands/converge.md#L244-L268). In R10, test whether the existing [repeat split instructions](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/commands/speckit.multirepo.tasks.md#L109-L110) preserve prior tasks and checks when the hook runs. Also check for duplicate task IDs. Convergence reads the root file to choose the next ID.

### Proposed changes

- **R03 and R04.** Preserve the runtime behavior, installer roles, directory structure, locked tools, and test fixtures. Rename the extension and credit upstream under its [MIT license](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/LICENSE). Exclude the [legacy migration](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/install.sh#L188-L195) that removes another extension's files. Replace its upgrade cases with checks that existing installations survive. Keep publishing disabled.
- **R05 and R06.** Extend [readiness checks](https://github.com/joaopaschuino/speckit-multirepo/blob/1d4fe1be9e0fc556a8ea25add5985589116fa4fc/step/multirepo_implement/__init__.py#L625-L695) with Git checks before branch changes. Check each physical checkout once, even when a verification member shares its path.
- **R07 through R10.** First test repeated runs with the existing step. Reconcile central findings with member tasks before dispatch. Test whether a real agent can preserve task IDs, reopen library work, refresh both consumers, and repeat browser validation. Check for unresolved central work before release.
- **R11 through R13.** Keep approval rules and publication commands in project instructions. Test the required merge order and registry checks separately from member verification. Resolve whether handoff needs draft pull requests before convergence.
- **R14.** Test transfer between clones without force pushes. Compare temporary branches and exported stashes against the team's Git versions. Verify revision recovery without central commit hashes, interrupted pickup, and two competing claims. No transfer or ownership mechanism has been selected.
