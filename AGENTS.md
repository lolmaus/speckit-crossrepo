# Developing `speckit-crossrepo`

Use the [requirements](docs/requirements.md) for product behavior and the [roadmap](ROADMAP.md) for progress. Keep development tasks and session notes in the roadmap.

## Start a session

1. Read [Current work](ROADMAP.md#current-work) and the relevant requirements.
2. Run `git status --short --branch` and `git log -5 --oneline`. Inspect pending changes before editing.
3. Compare the recorded progress with the code, commits, and test results. Resolve discrepancies before relying on a completed step.
4. Follow the developer's current request. If asked to continue, resume at the next recorded action.

## Keep Spec Kit in test workspaces

Develop this extension without Spec Kit. Do not initialize Spec Kit in this checkout or generate specifications, plans, or task files to manage this project.

Install and exercise Spec Kit and the extension in disposable workspaces. Keep their generated state and member checkouts separate from this checkout. Use test remotes and registries for exercises that push changes or publish packages.

## Check scope and reuse upstream work

Check scope when planning a milestone, before each change, and during review.

1. Identify the requirement and the concrete scenario that needs the change.
2. Find the corresponding implementation in [Joao Victor's `speckit-multirepo`](https://github.com/joaopaschuino/speckit-multirepo). Use the revision recorded in the roadmap once selected.
3. Reuse its project structure, integration patterns, and tests. Make the smallest change that satisfies the requirement. Explain any departure in the milestone notes.
4. For a capability upstream lacks, verify an established Spec Kit example against the supported version. If none fits, discuss the gap with the developer before choosing a design.
5. Keep team policies in project configuration or instructions. Defer options and integrations that lack a concrete use case.

Credit upstream in the README. Describe what the project borrows and changes. Preserve copyright and license notices when copying files.

## Verify changes

Prefer a failing test before a behavior change. Follow the upstream test conventions. Run the relevant regression tests after the change.

Use fake agents to test dispatch and workflow behavior. When success depends on how an agent interprets instructions, also test with a real agent. Record what the agent did, where a person intervened, and what remains unverified.

## Write and save progress

Use [technical-writing](.agents/skills/technical-writing/SKILL.md) for user documentation, agent instructions, and all other Markdown. Apply the [unslop](.agents/skills/unslop/SKILL.md) review. Follow both skills for commit messages.

Update the roadmap at meaningful checkpoints, including before a session ends with unfinished work.

1. Update the active checklist and milestone status. Mark a milestone done only after verifying its completion criteria.
2. Replace the current work summary with the latest state. Include decisions and reasons, checks and results, blockers, and the next concrete action. Link to evidence where useful.
3. Review the diff. Keep unrelated work out of the commit.
4. Commit related changes and progress together. During early development, push directly to `main` without opening a pull request or cutting a release.
5. Verify the push. If work remains local, tell the developer which changes another checkout cannot yet recover.
