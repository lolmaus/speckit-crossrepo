# Roadmap for `speckit-crossrepo`

The [requirements](docs/requirements.md) define the extension's behavior. The [development instructions](AGENTS.md) describe how to work on it across sessions.

## Current work

**R02 is next.** The requirements, writing skills, and development instructions are in place. No upstream code has been imported.

The developer chose Git and Markdown for project tracking so that Spec Kit runs stay isolated in test workspaces.

Select a release of [`speckit-multirepo`](https://github.com/joaopaschuino/speckit-multirepo) for inspection. Record its tag and commit in the [R02 assessment](#r02-assessment-checklist). Check that release's code before relying on earlier observations about the reference team's installed copy.

There are no known blockers. Extension tests have not run yet.

## Milestones

Keep milestone IDs stable. The order after R02 is provisional. Revise dependencies if the upstream assessment changes the plan.

Use `Planned`, `In progress`, `Blocked`, `Awaiting review`, `Done`, or `Deferred`. Record the reason for a blocked or deferred milestone. Add a short checklist only for the work at hand.

### Establish the baseline

| ID | Milestone | Depends on | Status | Completion criteria |
| --- | --- | --- | --- | --- |
| R00 | Requirements | None | Done | The [requirements](docs/requirements.md) cover the reference workflow, constraints, and open decisions. |
| R01 | Development workflow | R00 | Done | A fresh session can find the rules, current state, and next action in this checkout. |
| R02 | Upstream assessment | R01 | Planned | The developer has reviewed the proposed changes against a pinned release and its tests. |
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

Keep the assessment in this section. Link findings to source files at the selected revision. Leave the import for R03.

- [ ] Record the upstream tag, commit, and supported Spec Kit version.
- [ ] Trace installation, registration, hooks, and workflow execution.
- [ ] Trace task distribution, agent dispatch, verification, and recovery.
- [ ] Identify the upstream test commands, fixtures, and examples to reuse.
- [ ] Compare the workflow with the [open decisions](docs/requirements.md#open-decisions). Identify what can stay unchanged and what needs evidence from an experiment.
- [ ] Review the proposed changes with the developer and update the roadmap.
