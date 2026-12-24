"""Shared setup for disposable Spec Kit projects and fake workers."""

import json
import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures"
CHECK = ".specify/extensions/crossrepo/scripts/python/check.py"
FEATURE = "specs/001-demo"


def run(cwd, *args, ok=True, **env):
    result = subprocess.run(
        args,
        cwd=cwd,
        env=os.environ | env,
        text=True,
        capture_output=True,
        stdin=subprocess.DEVNULL,
        check=False,
        timeout=90,
    )
    if (result.returncode == 0) != ok:
        raise RuntimeError(
            f"{args[0]} exited {result.returncode} in {cwd}\n{result.stdout}{result.stderr}"
        )
    return result.stdout + result.stderr


def sandbox_env(root: Path, worker: str) -> dict[str, str]:
    home = root / "home"
    home.mkdir(mode=0o700)
    return {
        "HOME": str(home),
        "XDG_RUNTIME_DIR": str(home),
        "PNPM_HOME": str(home),
        "SPECKIT_INTEGRATION_CLAUDE_EXECUTABLE": str(FIXTURES / worker),
        "FAKE_AGENT_LOG": str(root / "calls"),
    }


def init(path):
    path.mkdir()
    run(path, "git", "init", "-q", "-b", "main")
    run(
        path,
        "specify",
        "init",
        "--here",
        "--integration",
        "claude",
        "--script",
        "sh",
        "--ignore-agent-tools",
        "--force",
    )


def install(path, role="central", **kwargs):
    return run(path.parent, ROOT / "install.sh", role, path, **kwargs)


def workspace(tmp_path, producer, *clients):
    central = tmp_path / "central"
    init(central)
    install(central)
    members = []
    for name in (producer, *clients):
        path = tmp_path / name
        init(path)
        install(path, "member")
        members.append(
            {
                "id": name,
                "path": f"../{name}",
                "depends_on": [] if name == producer else [producer],
            }
        )
    manifest = {
        "schema_version": "1.0",
        "workspace": {"id": "demo", "name": "Demo"},
        "members": members,
    }
    (central / ".specify/workspace.yml").write_text(yaml.safe_dump(manifest))
    feature = central / FEATURE
    (feature / "tasks").mkdir(parents=True)
    (feature / "spec.md").write_text("# Demo\n")
    return central, feature


def workflow(central, name, run_id, *, ok=True, **inputs):
    run(central, "python3", CHECK)
    if name != "multirepo-check":
        inputs.update(confirm="approve", review="approve")
    args = [arg for k, v in inputs.items() for arg in ("-i", f"{k}={v}")]
    run(
        central,
        "specify",
        "workflow",
        "run",
        name,
        "-i",
        f"feature={FEATURE}",
        *args,
        "--json",
        ok=ok,
        SPECKIT_WORKFLOW_RUN_ID=run_id,
    )
    state = json.loads(
        (central / ".specify/workflows/runs" / run_id / "state.json").read_text()
    )
    if state["status"] != ("completed" if ok else "failed"):
        raise RuntimeError(
            f"Unexpected workflow status for {run_id}: {state['status']}"
        )
    step = "check" if name == "multirepo-check" else "implement"
    return state["step_results"][step]["output"]


def calls(tmp_path):
    return [
        Path(line[4:]).name
        for line in (tmp_path / "calls").read_text().splitlines()
        if line.startswith("cwd=")
    ]
