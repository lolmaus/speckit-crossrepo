# Requirements for `speckit-crossrepo`

`speckit-crossrepo` is a planned Spec Kit extension for teams that develop one feature across several Git repositories. The central repository holds the feature specification, plan, tasks, and progress. Member repositories hold the code.

The extension must support the full workflow of `lib-ai-speckit`. The reference case is an API contract library that a frontend and a backend use. Developers need to test changes in both applications before they publish the library.

## Credit and reuse

[Joao Victor's `speckit-multirepo`](https://github.com/joaopaschuino/speckit-multirepo) provides the foundation for this project. Its authors developed the central workspace model, task distribution, agent dispatch, verification, and test infrastructure that we plan to reuse.

The project README must credit the upstream authors prominently, link to their work, and identify what we copied, adapted, and changed. Retain the upstream copyright and license notices with borrowed code.

Keep the project recognizable to an upstream contributor. Copy the upstream project structure, Spec Kit integration patterns, and approach to testing. Follow upstream conventions for commands, prompts, configuration, scripts, packaging, and installation.

Reuse working implementations first. Adapt them where a requirement calls for different behavior. For a capability that upstream lacks, follow an established Spec Kit example and verify it against the supported version. If no example fits, document the gap and revisit the requirement with the developer.

## Scope and development rules

The extension should be suitable for the Spec Kit extensions catalog. A second team must be able to use it without adopting the reference team's repository names, Git host, package manager, branch names, language, or approval rules.

Check scope during planning, before each change, and during review.

1. Identify the requirement and the concrete workflow that the change supports.
2. Compare the change with the upstream implementation. Explain any departure.
3. Keep team conventions in project configuration or instructions. Check whether an existing Spec Kit facility already covers the need.
4. Defer speculative options, integrations, and abstractions. Record a concrete use case before expanding scope.

Prefer test-first development. Reproduce the behavior with a failing test where practical. Follow upstream's use of fixtures, fake agents, and end-to-end workflow tests. For behavior that depends on prompt interpretation, also exercise the workflow with a real agent. Record what the agent did and where it needed human intervention.

Use the `technical-writing` skill for all user-facing documentation, agent instructions, and other Markdown artifacts. Apply its `unslop` review.

During early development of `speckit-crossrepo`, contributors may commit and push directly. Pull requests and releases are optional at this stage. Teams using the extension retain their own approval rules.

## Feature lifecycle

### Prepare the workspace

Before a new feature starts, check the central repository and all member repositories. Identify missing checkouts and use the upstream bootstrap and readiness checks where applicable.

1. Check for uncommitted changes, untracked files, unpushed commits, and branches that have diverged from the remote.
2. Report each affected repository and preserve existing work. Resolve unsafe states with the developer before switching branches.
3. Switch each repository to its designated base branch and update it from its remote. Verify the starting revision.
4. Check that the proposed feature branch name is available across the workspace. The reference team uses one name for every repository.
5. Create the feature branches from the updated bases. Run the project's dependency installation steps.

Before editing code, present the implementation plan for review. Check the branches and working directories again. If unrelated changes appeared during planning, pause for the developer's decision.

### Develop and validate in short iterations

The plan must preserve the order of work across repositories. A repository can require further changes after its own checks pass. The agent must be able to return to the library when a consumer exposes a flaw.

Each iteration in the reference project follows this sequence.

1. Change the API contract for one part of the feature.
2. Install or refresh the local library in both applications. Verify that both use the intended local build.
3. Update the frontend and backend. Independent work can proceed in parallel.
4. Run the relevant type checks and tests in the consumers. Validate the integrated behavior in the browser.
5. Record the results. If the behavior exposes a contract flaw, repeat the iteration with a revised contract.

If the agent cannot run the application, it must tell the developer which checks remain and request manual validation. An unperformed check stays open.

Once the feature works end to end, run `speckit.converge` while the consumers still use the local library. Resolve any findings and repeat validation as needed. Successful convergence is a prerequisite for the library release process.

### Manage commits and reviews

The extension must track each repository's branch, commits, push status, and pull request. This document uses *pull request* for both pull requests and merge requests.

The agent proposes commits at meaningful milestones. Before committing, it checks that the current branch permits commits and that the remote has not advanced unexpectedly. If the remote has advanced, the agent reports the conflict risk before proceeding.

Follow the team's rules for commit messages, approvals, pushes, and history changes. Preserve required approvals across retries. The agent must distinguish a request to create a pull request from permission to approve or merge it.

Track review feedback, required checks, and merge status. Report the next action and who must take it. Avoid repeated approval requests for work the developer has already authorized.

### Release the library and finish the feature

The reference project requires the following order after local convergence.

1. Create the library pull request. Wait for review and merge.
2. Follow the project's release procedure. Monitor automatic publication in the reference project. For a team that publishes manually, run the approved release commands.
3. Confirm that the expected version is available in the package registry. For the reference project, verify that the release tag points to the release commit.
4. Replace local dependencies with the published version in every consumer. Check for leftover overrides and version differences. Repeat the relevant consumer checks.
5. Commit and push the consumer changes. Create the frontend and backend pull requests and track both through review and merge.
6. Finalize the central feature artifacts. Create the central pull request and track it through review and merge.

If publication fails, diagnose the failure and keep the consumers on hold. A successful library merge alone gives no assurance that consumers can install the package.

The feature is complete once all required member changes and the central artifacts have merged into their target branches.

## Handoff and pickup

Provide handoff and pickup skills that work at any point in the feature lifecycle. A developer can switch agents after reaching a usage limit, move between computers, or transfer work to a colleague.

Keep a shared, machine-readable journal for each feature in JSON or YAML. Add a structured entry for each handoff and pickup. Preserve earlier entries so another session can follow the history of the work and its ownership.

Store recovery details in fields that an agent can read without parsing a Markdown note. At handoff and pickup, use the journal to summarize the work for the developer in chat.

### Handoff

Handoff must preserve unpushed commits and unfinished changes, including new files that belong to the feature. The receiving session must be able to recover the work without access to the original conversation or computer.

Use dedicated snapshot branches to preserve the staged and unstaged versions separately. Keep the delivery branches and reviews unchanged. Each repository carries its own commit history. The central record identifies the shared snapshot without listing member commit hashes.

The central feature artifacts must record enough information to recover the following state.

| State | Information needed for pickup |
| --- | --- |
| Workspace | Affected repositories, branches, how to recover pending changes, and local dependency overrides |
| Feature | Completed and open tasks, decisions and reasons, failed approaches, blockers, and the next action |
| Validation | Checks performed, results, and remaining checks |
| Delivery | Open pull requests, pending reviews, merges, and package publication status |
| Ownership | Who handed off the feature and when, plus the developer and session that claimed it, if any |

Verify that the receiving session can retrieve each repository's changes before declaring the handoff complete. Report any partial transfer. Give the developer a central branch or pull request to use for pickup.

After handoff, the original agent must stop work on the feature. Even the original developer must use pickup to continue.

### Pickup and ownership

1. Resolve the feature from the central branch or pull request. Ask the developer if the match is ambiguous.
2. Read the shared journal. Check whether another session has claimed the feature.
3. Check local repositories for unrelated work. Fetch the remote branches and check for missing branches or unexpected divergence. Resolve discrepancies before restoring pending changes.
4. Check out the intended revisions. Restore pending changes and local dependencies.
5. Summarize where work stopped, what remains, and which actions need approval.
6. Publish the claim to the shared remote and confirm that it succeeded before continuing feature work.

Two sessions that attempt pickup at the same time must not both proceed. Publish competing claims to a shared central handoff branch. The guard must distinguish two sessions run by the same developer on different computers. A cooperative check by participating agents is sufficient. The extension need not prevent manual Git operations.

## Further needs identified in the reference project

The reference team's agent instructions describe the following needs. The project must accommodate these rules. Some can remain team instructions or verification commands. Dedicated extension features for each rule would require separate justification.

| Need | Reference project behavior |
| --- | --- |
| Environment checks and recovery | Check required commands in the worker's directory with its permissions. After failure, inspect local and remote effects before retrying. Resume approved work after recoverable issues. |
| Independent features | Allow separate workspaces for unrelated features. The team currently uses separate clones. |
| Workspace consistency | Check runtime, package manager, and shared library versions across repositories, including consumers outside the initial task list. |
| Change impact | When the contract changes, check the backend, gateway routes, frontend calls, and mocks. Include consumers that validate the API without importing the library. |
| Shared instructions | Apply central guidance and each member's local rules. Give delegated agents access to relevant documentation and skills. |
| Service access | Check access to the Git host and issue tracker. The team prefers command-line clients with a configured fallback. Access alone grants no approval. |

The reference team's other conventions include explicit approval for commits and pull requests, immediate pushes after commits, changelog entries for library changes, and restrictions on rewriting published history.

## Open decisions

- How should the extension preserve short iterations while reusing upstream task distribution and agent dispatch?
- How should the team recover ownership if a session becomes unavailable after it has claimed a feature?
- Which team rules need explicit extension support beyond existing Spec Kit commands, constitutions, and verification checks?
