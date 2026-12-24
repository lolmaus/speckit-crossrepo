"""Write the reviewed upstream commit and central workflow file checksums."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

checkout = Path(sys.argv[1])


def git(*args):
    return subprocess.check_output(["git", "-C", checkout, *args])


commit = git("rev-parse", "HEAD").decode().strip()
step = "step/multirepo_implement"
paths = (
    git("ls-tree", "-r", "--name-only", commit, step, "workflow").decode().splitlines()
)
files = {}
for path in paths:
    if path.startswith("workflow/") and not path.endswith("/workflow.yml"):
        continue
    target = path.replace(step, "steps/multirepo-implement").removeprefix("workflow/")
    files[target] = hashlib.sha256(git("show", f"{commit}:{path}")).hexdigest()
lock = Path(__file__).resolve().parents[2] / "upstream.json"
lock.write_text(json.dumps({"commit": commit, "files": files}, indent=2) + "\n")
