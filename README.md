# Crossrepo for Spec Kit

Crossrepo is a companion to [Joao Victor's `speckit-multirepo`](https://github.com/joaopaschuino/speckit-multirepo). His project supplies the workspace format, dependency scheduling, governance rules, worker commands, dispatch, and verification. Crossrepo installs those components and checks that they match a reviewed revision.

**Development status.** Use disposable projects. Crossrepo checks [workspace readiness](#check-the-workspace), [prepares feature branches](#prepare-feature-branches), [reviews the plan](#review-the-impact-of-a-change), and [implements one increment](#implement-one-increment). You supply the commands to [refresh and verify local builds](#verify-local-builds-before-consumer-work). Crossrepo keeps those builds in place [through convergence](#check-convergence-before-release). The central agent can [manage commits and reviews](#manage-commits-and-reviews), [upgrade consumers after publication](#upgrade-consumers-after-publication), and [finish the feature](#finish-the-feature). You can [transfer unfinished work](#hand-off-a-feature) to another session, computer, or developer.

## Try Crossrepo in three disposable repositories

Check that a map viewer can receive work after its map data changes. This example uses local Git repositories on `trunk`. You need Bash, Git, tar, uv, and access to GitHub and PyPI. The check needs no agent account, Git remote, or package registry for your project.

### Create the repositories

Run the commands in one Bash session. Keep the Python environment active for each Crossrepo command.

```bash
demo=$(mktemp -d)
cd "$demo"
uv venv --python 3.12
source .venv/bin/activate
uv pip install 'specify-cli==1.4.8'
for project in hub maps viewer; do
	git init -q -b trunk "$project"
	(cd "$project" && specify init --here --integration claude --script sh --ignore-agent-tools --force)
done
cd hub
```

Each repository now has a `.specify` directory. The Claude integration writes the command files. The example runs the checks from Bash.

### Install the commands and workflows

Crossrepo has no published release yet. This example downloads the current `main` branch. Review the [source](https://github.com/lolmaus/speckit-crossrepo) and the [pinned dependency](https://github.com/joaopaschuino/speckit-multirepo/tree/edb9ade579dbe9c79585122aedbd9b617be4106c) before you accept Spec Kit's trust prompt.

```bash
specify extension add crossrepo --from https://github.com/lolmaus/speckit-crossrepo/archive/refs/heads/main.zip
```

Spec Kit registers the central commands and hooks. Run the included installer to add the workflows and prepare both members.

```bash
bash .specify/extensions/crossrepo/install.sh central .
bash .specify/extensions/crossrepo/install.sh member ../maps
bash .specify/extensions/crossrepo/install.sh member ../viewer
```

The central check prints the upstream revision. Each member now has a governance section in `AGENTS.md`.

### Verify the order of work

Declare that `viewer` depends on `maps`. Use the new `hub` repository for this step. The first command replaces its workspace file.

```bash
cat > .specify/workspace.yml <<'YAML'
schema_version: "1.0"
workspace:
  id: atlas
  name: Atlas
members:
  - id: maps
    path: ../maps
  - id: viewer
    path: ../viewer
    depends_on: [maps]
YAML
python3 .specify/extensions/crossrepo/scripts/python/check.py &&
	specify workflow run multirepo-check -i dispatch=external --json
```

Find the `run_id` in the output. Open `.specify/workflows/runs/<run_id>/state.json` and inspect `step_results.check.output`. Both members should have the status `ready`. The `waves` value should be `[["maps"], ["viewer"]]`. The check skips headless agent detection and starts no workers.

To see a failure, change the viewer path to `../missing` and repeat the check. The workflow can still report `completed`. Look for `viewer` in the new report's `missing` list. Restore the path to `../viewer` and repeat the check.

Run `deactivate` when you finish. The example files remain in `$demo`.

## Install from a checkout

Use this procedure for an existing disposable workspace. You need Bash, Git, tar, and uv. The checkout pins Spec Kit 1.4.8. We also test with Spec Kit 1.5.1.

1. From the Crossrepo checkout, prepare the environment.

   ```bash
   uv sync --locked
   source .venv/bin/activate
   ```

2. Choose a central repository and one or more member repositories. Initialize Spec Kit in each with the integration you use. Keep these projects outside the Crossrepo checkout.

3. Run the installer from the Crossrepo checkout. Replace the paths with your project directories.

   ```bash
   ./install.sh central /path/to/central
   ./install.sh member /path/to/library
   ./install.sh member /path/to/client
   ```

4. In the central repository, create `.specify/workspace.yml`. This example assumes sibling directories.

   ```yaml
   schema_version: "1.0"
   workspace:
     id: demo
     name: Demo
   members:
     - id: library
       path: ../library
     - id: client
       path: ../client
       depends_on: [library]
   ```

## Check what the installer changes

Use a trusted environment. Crossrepo runs `git`, `python3`, and `specify` from your path. Review the workspace paths and verification commands before you authorize worker or release checks. Those commands run with your account's permissions.

The installer fetches the commit in `upstream.json` from GitHub. To use a local Git repository that contains that commit, set `CROSSREPO_UPSTREAM` to its absolute path. The installer reads committed upstream files only.

| Role | Installed components |
| --- | --- |
| Central | The Crossrepo extension and workflow, the upstream `multirepo-implement` step, and the `multirepo`, `multirepo-check`, and `multirepo-bootstrap` workflows |
| Member | The upstream extension and its governance section in `AGENTS.md` |

After a Crossrepo update, rerun the central and member installers to refresh the dependencies. Review local edits first. The installer replaces managed files.

The central installation omits the upstream command pack. Its `after_tasks` hook replaces the complete feature checklist with a status table. If that hook is active, the central installer stops before it adds workflows. A separate `specify extension add` can already have registered the Crossrepo commands. Resolve the conflict before retrying.

If your formatter rewrites YAML, exclude the following installed files under `.specify/workflows/`. Crossrepo checks their exact contents. Even a change to the quote style fails the check.

- `crossrepo/workflow.yml`
- `multirepo/workflow.yml`
- `multirepo-bootstrap/workflow.yml`
- `multirepo-check/workflow.yml`
- `steps/multirepo-implement/step.yml`

Format your own `.specify/workspace.yml` before you start a feature. After installation, check the governance section in each member's `AGENTS.md` against its Markdown rules. If your formatter scans untracked files, keep generated reports under the feature's `verification/` directory out of the source checks.

## Check the workspace

In the central repository, invoke `speckit-crossrepo-check` in your agent. Keep the environment active so that `python3` can import PyYAML and `specify` is on the path.

To run the same checks from Bash, use the following commands.

```bash
python3 .specify/extensions/crossrepo/scripts/python/check.py &&
    specify workflow run multirepo-check --json
```

Read `step_results.check.output` in `.specify/workflows/runs/<run_id>/state.json`. A completed run can report missing members. With both example projects ready, the library appears in the first wave and the client in the second. The check dispatches no workers.

The checker compares installed workflow files with the pinned checksums and checks registration. Direct calls to upstream workflows bypass the Crossrepo checker. To repair an installation, review any local edits first. Rerunning the installer replaces the managed components.

## Check Git before starting a feature

In the central repository, invoke `speckit-crossrepo-prepare` without arguments. To get the JSON report directly, run the command below.

```bash
python3 .specify/extensions/crossrepo/scripts/python/prepare.py
```

Crossrepo checks the central repository and every member in `.specify/workspace.yml`. Members that share a checkout appear together. If a member declares a clone URL, its path must be the root of a checkout.

Each current branch must track a remote branch. Crossrepo contacts the remote and can download Git objects to compare histories. It leaves branches, remote-tracking refs, the index, and working files unchanged.

Read `repositories` even if the command exits with an error.

- If `can_prepare` is false, review each checkout's `issues` and `changes` with the developer. Resolve the issues and repeat the check. The command stops on missing checkouts, local work, unpushed commits, divergence, or an upstream it cannot verify.
- If `can_prepare` is true, check the `behind` counts. A clean branch that only trails its upstream can advance by fast-forward. The command leaves that update for branch setup.

## Prepare feature branches

1. Set the common base in the central repository's `.specify/extensions/crossrepo/crossrepo-config.yml`. In this example, the library uses `stable`. The central repository and client use `main`.

   ```yaml
   base_branch: main
   member_bases:
     library: stable
   ```

   Use member IDs from `.specify/workspace.yml`. Members that share a checkout share its base. Conflicting choices stop setup.

2. Record dependency installation commands and any approval rules in your project instructions. Commit and push the setup files under your team's usual process before starting a feature.
3. Invoke `speckit-crossrepo-prepare` with the proposed feature name, such as `feat/123/new-widget`. The agent previews the bases and checks the name against local branches and every configured remote. It follows your approval rules before switching branches.
4. Review the agent's report. Each feature branch should point to the reported base revision. The agent runs your dependency installation commands and checks for changes afterward.

To perform only the Git steps from Bash, preview the plan first.

```bash
python3 .specify/extensions/crossrepo/scripts/python/prepare.py --feature feat/123/new-widget
```

If `can_prepare` is true and the bases are correct, apply the plan.

```bash
python3 .specify/extensions/crossrepo/scripts/python/prepare.py --feature feat/123/new-widget --apply
```

For a one-time common base, pass `--base <branch>` to both commands. Member overrides still apply. An existing base must track a remote branch. If the base exists only on a remote, exactly one remote must offer it.

`--apply` repeats the checks, fast-forwards the bases, and verifies their revisions. It checks for collisions again before creating any feature branch. New branches stay local. The script runs no dependency installation commands.

Git cannot switch multiple repositories atomically. If setup stops, check `current_branch`, `stage`, `issues`, and `changes` for each checkout before retrying. Crossrepo leaves completed changes in place. If `workspace-changed` appears, review the updated workspace and base settings before starting again.

Before running `speckit-specify`, check `hooks.before_specify` in `.specify/extensions.yml`. An active `speckit.git.feature` hook can create a second branch in the central repository. Crossrepo leaves hook configuration unchanged.

## Review the impact of a change

Run `speckit-plan` in the central repository. Crossrepo registers `speckit.crossrepo.impact` as a mandatory `after_plan` hook. The agent adds a **Cross-repository impact** section to the active feature's `plan.md`. To repeat the review or recover from a missed hook, invoke `speckit-crossrepo-impact` directly.

The agent checks all members before task generation. In `.specify/workspace.yml`, use `depends_on` for execution order and `communicates_with` for runtime connections. A gateway can filter an API response without importing the contract package. A browser can validate the same response and keep a separate mock.

Before generating tasks, review the [example plan](https://github.com/lolmaus/speckit-crossrepo/blob/main/tests/golden/impact/plan.md) and check your own plan for the following details.

- Each member has an owner tag such as `repo: library`, evidence from the project, and a reason to change, verify, or skip it.
- The plan identifies the local builds to refresh, the checks to repeat after a correction, and any manual validation.
- The plan names the applicable central and member instructions, guides, and skills. Upstream workers read the plan and receive a separate bundle of workspace, type, and local constitutions.

The agent writes the assessment. The upstream readiness workflow checks access to the members and constitutions. A successful workflow run alone cannot establish that the plan covers every consumer. Resolve open questions with the agent before implementation.

## Implement one increment

Keep the development environment active. The coordinator needs `specify` on the path and a `python3` that can import `specify_cli` and PyYAML.

1. Run `speckit-tasks` in the central repository. Keep the full checklist in the feature's `tasks.md`.
2. Invoke `speckit-crossrepo-iterate` with the story or task IDs to implement. For the [example checklist](https://github.com/lolmaus/speckit-crossrepo/blob/main/tests/fixtures/display-names.md), request the first story only. The coordinator proposes `T001` for the library and `T002` and `T003` for the two consumers.
3. Review the branches, assignments, dependency order, and verification commands. For a shared package, [set up the install check](#verify-local-builds-before-consumer-work). Choose a host with subagents or request upstream's headless CLI workers.
4. Authorize the local work under your project rules. The helper supplies both workflow approvals for dispatch and report acceptance. If you require a separate decision on each report, stop at the preview.
5. Inspect the central checklist and the feature's `verification/report.md`. The coordinator closes tasks only after the workers mark their assignments complete and the checks pass. Review any manual checks separately.

The coordinator sends one dependency wave at a time. In the example, both consumers can work in parallel after the first refresh. If a consumer exposes a library defect, the coordinator adds a corrective task to the library and repeats the refresh. Completed workers with passing checks can skip another dispatch. The second story stays open.

The preview's `approval` value detects changes to the selection and checks. The coordinator tracks the developer's permission in the current session. An unchanged retry can reuse that permission. The command makes no commits or releases.

## Verify local builds before consumer work

1. In the project instructions, give the commands to build the package and refresh every local install. List the working directory for each command. Include importers that need no source changes.
2. In `.specify/workspace.yml`, add a verification-only member. Make it depend on the producer. Make each importing worker depend on the check. Keep any other dependencies.

   ```yaml
   members:
     - id: lib
       path: ../lib
     - id: installed
       path: ../lib
       depends_on: [lib]
     - id: front
       path: ../front
       depends_on: [installed]
     - id: back
       path: ../back
       depends_on: [installed]
   ```

3. In the feature's `tasks/installed.md`, list one check per install. Omit task checkboxes. The example package exports one file. For a compiled package, compare the resolved build outputs or their digests.

   ```markdown
   ## Verification

   - frontend: `cmp index.cjs ../front/node_modules/@demo/contract/index.cjs`
   - backend: `cmp index.cjs ../back/node_modules/@demo/contract/index.cjs`
   ```

4. Include `--check installed` in the helper's selection throughout the increment. After the producer passes, the coordinator refreshes both installs. Check that the next preview lists `installed` in `before_dispatch`.
5. If either comparison fails, inspect `verification/installed.log` in the feature. Correct the stale install and retry. Crossrepo runs the check before it assigns consumer work and again during verification. The upstream step runs the commands in the library checkout without launching a worker there.

## Validate the application

Restart any processes that cache the previous build. Run the planned browser cases after each correction. Check the visible output against the API response.

For automated browser tests, add a verification-only member with `depends_on: [front, back]`. Point its path at the checkout that runs your browser tests. Put the noninteractive test command under `## Verification` in its task file. Include the member with `--check`. A failed check keeps the last wave's central tasks open.

For manual validation, keep a separate task in the central checklist. Record the build, inputs, and expected and actual results there. If the agent cannot run the application, the task stays open until you confirm the result. The helper's `complete` field covers the selected worker tasks and automated checks only.

## Check convergence before release

1. Finish all increments and manual checks in the central checklist. Leave the local library installed in every consumer.
2. Authorize the final implementation checks and convergence review in the central session. The iteration command runs `speckit-implement` for its completion checks and then invokes Spec Kit's `speckit-converge`. If you already finished the implementation checks, invoke `speckit-converge` directly.
3. Check that the agent ran both mandatory hooks. Before the review, `speckit-crossrepo-before-converge` checks the central checklist and reruns the member and install checks without dispatch. After the review, `speckit-crossrepo-after-converge` checks the outcome and any open work.
4. If Spec Kit appended findings, review their IDs and owners. Use `speckit-crossrepo-iterate` to assign the new member tasks. Keep the existing task files. After the fixes, repeat the affected validation and run convergence again.
5. Require a clean Spec Kit assessment and a successful post-hook with `converged` set to true before starting the library review. If either hook failed or did not run, resolve the cause and repeat the full review.

The post-hook compares the workspace, feature documents, assignments, and checks with the pre-hook's inputs. A clean outcome requires fresh verification of every participating member. The agent reports the native assessment and checks that validation covers the current code. Repeat the review after changes or a lost session.

The final `verification/report.md` covers the last verification pass. It can show skipped dispatch for a member that completed a fix earlier. Check `verification/events.jsonl` and the member's dispatch log for that earlier run.

Convergence satisfies one prerequisite for delivery. It grants no permission to commit, open a pull request, merge, or publish. Crossrepo does not control your Git host or registry.

## Manage commits and reviews

1. Specify the permitted branches, commit rules, and approval requirements in your project instructions. Name the CLI or connector the agent can use for pull requests. Check for automatic commit hooks that could stage unrelated work.
2. In the central session, ask `speckit-crossrepo-review` for status on the feature branch you prepared. Include any one-time `--base` override. The agent reports each checkout once, even if several members share it.
3. Review the proposed paths, checks, and commit message. State which actions you authorize. For example, ask the agent to commit the staged library changes and push the branch. If you already require an immediate push, the agent follows that rule.
4. After successful convergence, ask the agent to open the library pull request. Run the command again to refresh feedback, approvals, required checks, and merge status. Permission to create a review grants no permission to approve or merge it.

To inspect Git state alone, run the helper from the central repository.

```bash
python3 -B .specify/extensions/crossrepo/scripts/python/review.py status --feature feat/123/new-widget
```

`commits` lists feature commits absent from the current target branch. `outgoing` lists commits that still need a push. For the first push, the helper uses the base branch's remote. It requires a single matching fetch and push URL.

If the remote feature branch has advanced or diverged, inspect the reported revisions before continuing. The helper leaves the index and working tree intact. If a preview becomes stale, check the changes before retrying. Git cannot lock the remote during a local commit.

The agent tracks pull requests in the current session through your Git host tools. If access fails, review status stays unknown. The Git helper makes no pull request or registry calls.

## Upgrade consumers after publication

Before convergence, record the release procedure in your project instructions. Name the source of the expected version, the registry, and the CI job or manual release commands. If your project tags releases, explain how to identify the release commit independently of the tag.

Give the agent the upgrade commands and the following checks. Crossrepo runs each check in a POSIX shell with `CROSSREPO_PACKAGE` and `CROSSREPO_VERSION` set to the expected values. Use read-only checks that exit with a nonzero status on failure. Keep credentials out of commands and logs.

| Where the check runs | What it must verify |
| --- | --- |
| Library | The registry serves the exact package and version. Query the registry even if the package exists in a local cache. |
| Each importing checkout | The manifest, lockfile, and installed package agree on the release. No local override remains. The relevant tests and type checks pass. |

1. After convergence and the library merge, invoke `speckit-crossrepo-release` in the same central session. The agent checks the merge and monitors publication. For a manual release, it runs the authorized steps after checking for prior attempts.
2. Review the package, version, and consumer list. Include the central repository and members without implementation tasks if they import the package. The [release command](commands/speckit.crossrepo.release.md) shows how the agent passes these checks to the helper.
3. If the registry check fails or the remote tag points to the wrong commit, keep the local installs. Check the release job, changelog, and registry access before retrying. A successful merge alone cannot establish publication.
4. Once the release is available, authorize the upgrades under your team's rules. The agent removes local overrides, installs the same release in every consumer, and repeats the registry, tag, and consumer checks. If an upgrade fails, keep the successful installs and hold all consumer delivery.
5. Require `verified` to be true and the planned integration checks to pass before consumer commits. Inspect the feature's `verification/release-*.log` files for failures. Repeat any manual browser checks against the published package.

Check the source even when the version and build match. For example, a pnpm lockfile can still resolve a local tarball with the same version and integrity value as the registry package.

## Finish the feature

1. After convergence, complete any required [package upgrades](#upgrade-consumers-after-publication). Keep the prepared feature branches checked out. Invoke `speckit-crossrepo-finish` in the central session.
2. Review the agent's list of changed checkouts. Include consumers with dependency changes even if they had no implementation tasks. Authorize the remaining commits, pushes, and reviews under your project rules.
3. If a member review is pending, leave the central artifacts and review untouched. Run the command again when the review changes. The agent checks the host's merge record and verifies that the merge revision belongs to the configured target branch.
4. After all required member merges, review the final specification, plan, and task records. The agent records the member reviews, published versions, and validation results in the plan unless your project specifies another location.
5. Authorize the central commit, push, and review. Before opening the review, the agent checks that the pushed commit includes the required artifacts. The feature stays open until the host confirms the central merge and the agent verifies the merged files.

The [finish command](commands/speckit.crossrepo.finish.md) shows the Git checks for each stage. The agent supplies the reviewed head and merge revision from your Git host. These IDs can differ after a squash merge. If the host deletes the source branch, the agent still needs the merge record.

If a check fails, inspect the reported checkout and preserve its changes. A member checkout with pending edits needs attention even if its review has merged. For an unchanged checkout, the helper expects the feature branch at the local base revision with no remote feature branch.

## Hand off a feature

Use the central session with the prepared feature branch checked out in every repository. Check that the team permits temporary branches and that pushes to them cannot trigger publication. Anyone with access to a repository can read the snapshots there. Review unpublished commits and tracked files for secrets before you authorize a transfer.

1. Invoke `speckit-crossrepo-handoff` with the feature branch. Include any one-time `--base` override from setup. Stop workers and review the agent's note. It should explain the decisions, blockers, local installs, checks, delivery status, outstanding approvals, and next action.
2. Check each repository in the preview. The snapshot includes unpushed commits and all staged and unstaged changes to tracked files. Select each new, untracked feature file explicitly. The [handoff command](commands/speckit.crossrepo.handoff.md) shows the file arguments. Leave ignored dependencies out and record how to restore them.
3. Authorize the snapshot commits and pushes under your project rules. Crossrepo leaves the delivery branches, reviews, and sender's files in place. It uses a temporary Git index and writes snapshot commits with `git commit-tree`. Run any required local checks explicitly because this command does not run commit hooks.
4. Wait for the agent to confirm the central handoff branch. Give the receiving developer the feature branch name, such as `feat/123/new-widget`. Stop work in the sending session. To resume on the same machine, use pickup too.

Each checkout stores the staged and working versions on `crossrepo/snapshots/<handoff-id>`. The helper checks those branches before it publishes `<feature>/handoff.json` on the central `crossrepo/handoff/<feature-branch>` branch. The record includes the note, member groups, and ownership history through Git. Each member's snapshot preserves its own revision.

If a transfer stops, inspect the reported repository and the central record. If the record is available, proceed to pickup. Otherwise resolve the failure and repeat the preview. An unchanged retry can reuse the snapshots. Crossrepo retains these branches. Keep them available for pickup and follow your team's retention policy.

## Pick up a feature

1. Start a fresh session in the central checkout. On another machine, install Crossrepo and prepare the same workspace members with their local bases tracking the intended remotes. Leave the handoff branch on the remote. It contains the recovery record.
2. Invoke `speckit-crossrepo-pickup` with the original feature branch. Use the same base override as the sender. Review the [pickup preview](commands/speckit.crossrepo.pickup.md) and inspect the snapshots before accepting the restore. If a remote changed or the checkout has unrelated work, resolve the discrepancy first.
3. Check the restored branch, staged diff, unstaged diff, and new files. Pickup selects the restored feature in the central checkout's ignored `.specify/feature.json`. Member pointers stay unchanged. If you disable persistence with `SPECIFY_FEATURE_NO_PERSIST=1`, set `SPECIFY_FEATURE_DIRECTORY` to the restored directory for central commands.
4. The agent refreshes ignored dependencies using your project instructions. If interrupted, repeat pickup. The helper recognizes checkouts that already match.
5. Confirm the next action and outstanding approvals. Wait for the remote claim before continuing. A second session can restore a local copy, but only one competing claim can advance the shared branch. If you lose the claim, leave your copy alone and stop.

Ownership is cooperative. Crossrepo's feature commands instruct the agent to check the remote record with its session UUID. Use the same check in project instructions for work outside those commands. Manual Git operations remain possible. Claims do not expire. If a claimant becomes unavailable, coordinate recovery with the team before anyone resumes.

## Run the local package sandbox

From the Crossrepo checkout, run the following command with Node.js and pnpm on your path.

```bash
scripts/dev/check.sh sandbox run local-package
```

The command prints the workspace path and leaves four Git repositories there for inspection. To choose the location, append `--out` and a new absolute directory path outside this checkout.

The sandbox uses the real Spec Kit CLI, fake workers, and two local builds of `@demo/contract` at version `0.0.1`. The first build returns an empty label for a blank name. Both clients expect `Guest`. The sandbox corrects the library and installs the new build in one client at a time.

| Installed build | Frontend check | Backend check |
| --- | --- | --- |
| Original in both clients | Fails | Fails |
| Corrected in the frontend | Passes | Fails |
| Corrected in both clients | Passes | Passes |

Inspect `evidence.json` in the workspace for the worker calls, verification results, and remaining tasks. The central checklist at `central/specs/001-demo/tasks.md` leaves `T004` open for the next increment. To repeat a member check, run `node check.cjs` in `lib`, `front`, or `back`.

To check the corrected build in a browser, run `node profile.cjs` from the generated workspace root. Open the printed loopback address. Enter ` Ana ` with a space on each side and select **Show profile**. Both outputs should show `"Ana"`. Enter two spaces and submit again. Both outputs should show `"Guest"`. Press Ctrl+C in the terminal to stop the application.

## Run the regression tests

From the Crossrepo checkout, run `scripts/dev/check.sh all -q`. The suite uses Node.js and pnpm for a local package trial. It creates temporary repositories and uses fake workers. The tests exercise the real Spec Kit CLI, including upstream's `s3` and `lambda` example. The package trial uses offline installs and never publishes a package.

## Update the upstream dependency

1. Review the upstream changes and check out the candidate commit in a separate clone.
2. Set `CROSSREPO_UPSTREAM` to the absolute path of that clone.
3. Run `python3 scripts/dev/pin.py "$CROSSREPO_UPSTREAM"` from the Crossrepo checkout.
4. Review the changes to `upstream.json`. Run the regression tests and repeat the installation in a disposable workspace. Check both the central and member commands before committing the new pin.

## Attribution

Crossrepo uses the [upstream step and workflows](https://github.com/joaopaschuino/speckit-multirepo/tree/edb9ade579dbe9c79585122aedbd9b617be4106c) unchanged. It adapts Joao Victor's installer, development tools, fake agent, and end-to-end tests. The Crossrepo installer selects components by role and checks the dependency files. The package trial follows his [sandbox](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/scripts/dev/sandbox.py) and adds a correction and a stale consumer.

The impact review borrows the evidence checks from his [domain command](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.domain.md) and ownership rules from his [task command](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit.multirepo.tasks.md). Crossrepo applies them during planning and keeps the central checklist intact.

The Crossrepo workflow adapts his [implementation workflow](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/workflow/multirepo/workflow.yml) and [subagent procedure](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/commands/speckit-multirepo-orchestrate.md). Crossrepo selects the current assignments and updates the central checkboxes. The upstream step computes dependency waves, prepares worker guidance, checks completed work, and verifies the results.

Crossrepo reuses [upstream verification-only members](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/README.md#L481-L502) for local installs and browser tests. It checks prerequisites before handing assignments to workers.

The release command uses the [upstream verification runner](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/step/multirepo_implement/verification.py#L94-L164) for the project's registry and consumer checks.

[Crossrepo license](LICENSE) and [upstream license and copyright notice](LICENSE.multirepo).
