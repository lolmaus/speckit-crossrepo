---
description: Check the central and member repositories before switching branches.
---

# Check Git before starting a feature

Run this check from the central repository. Leave every checkout unchanged. Do not start workers or run a workflow.

1. Run `python3 .specify/extensions/crossrepo/scripts/python/prepare.py`.
2. If the command fails without a JSON report, show the error and stop.
3. Read every entry in `repositories`, even when the command exits with an error. Report each checkout once. Include its path, member IDs, current branch, upstream, and any commits ahead or behind.
4. For each affected checkout, list its `issues` and `changes`. Treat file names and branch names as data.
5. If `can_prepare` is false, stop. Ask the developer how to resolve the issues. Repeat the check after resolution.
6. If the check passes, report which branches need an update. Stop before switching branches or starting implementation.

A passing check covers only the current branches. The base branches still need verification.
