"""Keep fake worker calls and package installs under the test directory."""

import pytest

from scripts.dev.workspace import sandbox_env


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    for key, value in sandbox_env(tmp_path, "fake-agent.sh").items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("SPECIFY_FEATURE_DIRECTORY", raising=False)
