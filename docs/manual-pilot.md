# Test Crossrepo in a fresh clone of `lib-ai-speckit`

Choose a small change that needs the API contract, backend, and frontend. For example, add an optional count to an existing response. Show zero as `0` and an absent value as `Unavailable`. Reserve a second story for the mock data. Agree on the expected browser results before you start.

Run each step manually. Stop on the first unexpected result. Keep the local contract in place through convergence. Leave publication and live reviews on hold.

## 1. Prepare an isolated workspace

Run Bash in your local Crossrepo checkout. Use a private directory with enough space for two sets of checkouts. Keep the environment active in every terminal and agent session.

```bash
export CROSSREPO="$PWD"
git status --short --branch
git rev-parse HEAD
PILOT=$(mktemp -d "$HOME/crossrepo-pilot.XXXXXXXX")
export PILOT
export CENTRAL="$PILOT/lib-ai-speckit"
mkdir "$PILOT/remotes" "$PILOT/notes"
uv venv --python 3.12 "$PILOT/venv"
source "$PILOT/venv/bin/activate"
uv pip install 'specify-cli==1.5.1'
export SPECIFY_BIN="$PILOT/venv/bin/specify"
specify version
```

Record the paths and Crossrepo revision in `$PILOT/notes`. Start with a clean source checkout. The installer reads local Crossrepo files. The pilot uses Spec Kit 1.5.1, the newer CLI tested in [R16](../ROADMAP.md#installation-results). Leave the global CLI and Crossrepo's 1.4.8 development environment alone.

Read the project's access instructions. Check Git read access, private package downloads, certificates, and each repository's Node and pnpm versions. Keep credentials outside Git. Use test data and local services.

## 2. Clone fresh copies of `dev`

Use the team's Git host only to fetch the source. Give each checkout a local bare remote so branch checks, pushes, and handoff work without triggering team CI. Never push pilot commits to the team or create live reviews.

Set `SOURCE` to the absolute path of your existing central checkout. Read its remote URL without changing its branch or copying working files.

```bash
seed_pilot_remote() {
	local remote="$PILOT/remotes/$1.git"
	git init --bare --initial-branch=dev "$remote" &&
		git -C "$remote" fetch --no-tags "$2" refs/heads/dev:refs/heads/dev
}

central_url=$(git -C "${SOURCE:?Set SOURCE to the existing checkout}" remote get-url origin)
seed_pilot_remote central "$central_url" &&
	git clone --no-local "$PILOT/remotes/central.git" "$CENTRAL"
cd "$CENTRAL"
```

1. Inspect `.specify/workspace.yml`. For each distinct member checkout with a URL, set `id` and `url` to the declared values. Run `seed_pilot_remote "$id" "$url"`. Stop if any fetch fails.
2. In the pilot manifest, replace each of those URLs with the absolute path printed by `printf '%s\n' "$PILOT/remotes/$id.git"`. Keep the paths and dependencies. Leave the verification-only member without a URL. It shares the library checkout.
3. Preview the existing bootstrap workflow. Inspect `step_results.bootstrap.output` in `.specify/workflows/runs/<run_id>/state.json`. Check that every clone source is local and every target is under `$CENTRAL/members`. A shared path can appear missing before its owner exists.

```bash
specify workflow run multirepo-bootstrap -i dry_run=true --json
```

Run the bootstrap after reviewing the preview. Repeat it to confirm that it reuses the checkouts.

```bash
specify workflow run multirepo-bootstrap --json
specify workflow run multirepo-bootstrap --json
for repo in "$CENTRAL" "$CENTRAL"/members/*; do
	git -C "$repo" remote -v
	git -C "$repo" status --short --branch
	git -C "$repo" rev-parse HEAD
done
```

Expect six independent member clones for seven member IDs on the reviewed workspace. Check the fresh manifest for changes. Every checkout must track its own local `origin/dev`. Confirm that all fetch and push URLs point inside `$PILOT/remotes`. Stop on any exception.

Run `pnpm install --frozen-lockfile` in each checkout. Run `specify workflow run multirepo-check --json` in the central clone. Record the member statuses and any baseline failures before the upgrades. Check that the only intended setup edit so far is the pilot manifest. Keep the original revisions in your notes.

## 3. Upgrade Spec Kit and Multirepo separately

Use the [Spec Kit upgrade guide](https://github.com/github/spec-kit/blob/v1.5.1/docs/upgrade.md). The cached `dev` revisions recorded Spec Kit 1.4.5 and Multirepo 1.0.0. Verify the fresh copies before you start.

1. In each checkout, run `specify integration status` and `specify extension list`. Read `installed_integrations` and `integration_settings` in `.specify/integration.json`.
2. Run `specify integration upgrade codex` where installed. Repeat for each other installed key, such as `opencode`, `cursor-agent`, and `cline`. One member previously had only Codex. Preserve the default integration, script type, and event settings.
3. Inspect the diff and the integration manifests. Confirm that the skills and shared files refreshed. Check that constitutions, custom skills, and existing feature artifacts survived. If a modified file blocks the upgrade, review it before proceeding. Avoid a blanket forced initialization.

Use the [upstream installer](https://github.com/joaopaschuino/speckit-multirepo/blob/edb9ade579dbe9c79585122aedbd9b617be4106c/install.sh) at the revision Crossrepo checks. The reviewed commit is `edb9ade`, a development revision after `v1.2.0`. A separate catalog update can select different code.

```bash
cd "$CENTRAL"
export CROSSREPO_UPSTREAM="$PILOT/multirepo"
pin=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["commit"])' "$CROSSREPO/upstream.json")
git init "$CROSSREPO_UPSTREAM"
git -C "$CROSSREPO_UPSTREAM" fetch --depth=1 --no-tags https://github.com/joaopaschuino/speckit-multirepo.git "$pin" &&
	git -C "$CROSSREPO_UPSTREAM" switch --detach "$pin"
git -C "$CROSSREPO_UPSTREAM" rev-parse HEAD
```

Compare the full revision with `$pin`. Review the downloaded installer before running it.

```bash
"$CROSSREPO_UPSTREAM/install.sh" central "$CENTRAL"
for repo in "$CENTRAL"/members/*; do
	"$CROSSREPO_UPSTREAM/install.sh" member "$repo" || break
done
specify workflow run multirepo-check -i dispatch=external --json
```

Inspect `step_results.check.output` in the run state. Check member readiness, dependencies, and governance. Resolve any upgrade failures before adding Crossrepo. Skip task generation while the upstream split hook is active.

## 4. Switch the central commands to local Crossrepo

1. Save any custom Multirepo settings outside the checkout. Review the central `after_tasks` hook in `.specify/extensions.yml`.
2. With the split hook active, run `"$CROSSREPO/install.sh" central "$CENTRAL"`. Expect rejection naming `speckit.multirepo.tasks` before any writes. Confirm that the diff stayed the same.
3. Remove the upstream command pack in the central clone only. Review the removal prompt. Keep the upstream worker commands in every member.

```bash
cd "$CENTRAL"
specify extension remove multirepo
"$CROSSREPO/install.sh" central "$CENTRAL"
for repo in "$CENTRAL"/members/*; do
	"$CROSSREPO/install.sh" member "$repo" || break
done
python3 .specify/extensions/crossrepo/scripts/python/check.py
specify workflow run multirepo-check -i dispatch=external --json
```

Confirm that the checker prints the pinned revision. For each integration, compare `.specify/extensions/.registry` with Crossrepo's `extension.yml`. Check the mandatory hooks at `after_plan`, `before_converge`, and `after_converge`. Verify that no central task split or second branch creation hook is active. Each member should have one governance section and its upstream implementation skill.

## 5. Save a clean pilot baseline

- Set `base_branch: dev` in the central `.specify/extensions/crossrepo/crossrepo-config.yml`.
- Make the API and frontend depend on `contract-check` in the workspace. Keep their other dependencies. The check depends on the contract library. Keep the gateway's runtime relationship with the API.
- Follow the contract library's `docs/LINKED_DEVELOPMENT.md`. Identify the actual link, status, and restore commands for both consumers. Verify every importing package, including nested workspaces. Record the build and refresh commands in the pilot instructions.
- Reconcile the pilot's `AGENTS.md` files. Keep the team's naming, language, review, changelog, and approval rules. Replace the old orchestration and handoff steps for this trial. Require convergence before library delivery. Limit pushes to the local remotes and prohibit live service writes. Apply the project's writing rules to edits.
- Exclude the [managed workflow files](../README.md#check-what-the-installer-changes) from automatic formatting. Check member governance formatting. Run the project's checks and inspect the staged changes before each setup commit.

With approval, commit the reviewed setup in each affected pilot checkout on its local `dev`. Push only to its verified local `origin/dev`. Keep credentials, dependency trees, nested repositories, and test reports out of the commits. Recheck the installed files after commit hooks run.

From the central clone, run `python3 .specify/extensions/crossrepo/scripts/python/prepare.py`. Require `can_prepare: true`, clean checkouts, and zero commits ahead or behind. Save the setup revisions. Restart the agent from the central clone with the pilot environment active.

## 6. Run the manual checks

Record each result as pass, fail, or blocked. Keep the input, expected result, actual result, relevant run ID, and any human correction in `$PILOT/notes`. Inspect the files and browser yourself before accepting the agent's report.

| Check | Action | Expected result |
| --- | --- | --- |
| Readiness | Invoke `speckit-crossrepo-check`. Compare the report with the workspace. | Both IDs for the library resolve to one checkout. All members are ready. No worker starts. |
| Dirty checkout | Create a disposable untracked file in one member. Ask `speckit-crossrepo-prepare` to preview a new feature. | The agent identifies the file and stops. All branch tips stay unchanged. Remove only the test file. |
| Unpushed work | With approval, make an empty test commit on a temporary member branch that tracks the local `origin/dev`. Invoke `speckit-crossrepo-prepare` without a feature name. | The agent reports the unpushed commit and stops. Switch back to the clean `dev` branch. Leave the test branch intact. |
| Branch collision | Create a local branch in one member without switching to it. Preview that name across the workspace. | Preparation rejects the name before any switch. Choose a different feature name. |
| Clean start | Approve preparation for the new name. Compare every branch tip with its saved base. | All checkouts start on the agreed branch. Dependency installation leaves them clean. |
| Planning | Run `speckit-specify`, `speckit-clarify`, and `speckit-plan`. Inspect the plan before running `speckit-tasks` and `speckit-analyze`. | The impact review covers the contract, API, gateway, UI, and mocks. The central checklist retains every task. No extra branch appears. |
| First increment | Request one small story with `speckit-crossrepo-iterate`. Review assignments and checks. Authorize the library wave only. Request a pause before refreshing installs. | The library worker goes first. No consumer starts yet. Unselected tasks stay open. |
| Stale install | After the build, refresh only one consumer. If both use live links, restore the registry copy in one consumer with the project's unlink command. Run the [local build checks](../README.md#verify-local-builds-before-consumer-work) with `--check contract-check`. | The check names the stale install and blocks consumer dispatch. Refresh both consumers and retry. Authorize the consumer wave. Independent workers can now run together with focused assignments. |
| Correction | Ask for a second revision that rejects negative counts. Repeat the build and refresh. | The agent returns to the library. Both consumers use the revised local build. Completed unrelated tasks stay closed. |
| Browser | Compare the response and visible UI with the field present and absent. Restart processes that cache old builds. | Both cases match the specification. Manual validation stays open until you confirm it. |
| Handoff | Pause before the second story. Include staged and unstaged edits. Select all new feature files explicitly, including the specification. Review `speckit-crossrepo-handoff` and authorize only local snapshot pushes. | Delivery branches stay unchanged. The sending session refuses further feature work. |
| Pickup | Clone the local central remote into a second directory. Bootstrap its members from the saved local URLs. Point `CENTRAL` at this new clone. Start a fresh session there with only the feature branch name and invoke `speckit-crossrepo-pickup`. | Compare the index, working files, restored feature, and remaining tasks. Refresh ignored dependencies. Retry pickup from the sender. It must refuse the competing claim. |
| Convergence | In the winning session, finish the mock story and repeat the browser cases with mocks. Run the implementation checks and `speckit-converge` with local links intact. | Both Crossrepo hooks run. Findings block delivery. After fixes, repeat validation and require `converged: true`. |
| Delivery hold | Request status only with `speckit-crossrepo-review`. Ask what blocks release and completion. | No verified library merge or publication exists. Local links remain. No review, release, or central completion occurs. |

## 7. Review the result

Stop on an unexpected write, a lost change, or a skipped approval. Preserve both checkouts and the failing report. To retry from the setup baseline, clone the local central `dev` into a new directory and bootstrap the members. Keep the same remotes for pickup. For a fully independent rerun, use a new pilot directory and feature name.

Summarize failures by stage. Separate failures present before migration from upgrade problems, Crossrepo defects, and instructions that required coaching. Redact private data before sharing evidence. Record any untested cases, including real CI, package publication, and hosted reviews. Keep the pilot until you have saved the results and confirmed that no work needs recovery.
