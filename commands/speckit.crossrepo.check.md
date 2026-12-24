---
description: Check the installed dependencies and report workspace readiness.
---

# Check the central workspace

Run these checks at the root of the central repository. Stop on any error and report the failed check. Do not edit the configuration or dispatch workers.

1. Run `python3 .specify/extensions/crossrepo/scripts/python/check.py`.
2. Run `specify workflow run multirepo-check --json`.
3. Read the returned `run_id` and `status`. If the status differs from `completed`, report the workflow error and stop.
4. Open `.specify/workflows/runs/<run_id>/state.json`. Read `step_results.check.output`.
5. Report each member's status and any reason for that status. List the dependency waves and identify missing or held members.

A successful readiness check says nothing about branch freshness, pending changes, or completed feature work.
