from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    sys.platform != "win32",
    reason="PowerShell launchers are Windows-specific.",
)


@pytest.mark.parametrize(
    ("script_name", "expected_dependency"),
    [
        ("run_api.ps1", "uvicorn"),
        ("run_dashboard.ps1", "streamlit"),
    ],
)
def test_windows_launcher_uses_project_environment(
    script_name: str,
    expected_dependency: str,
) -> None:
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "scripts" / script_name),
            "-ValidateOnly",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Python 3.11" in result.stdout
    assert f"{expected_dependency} ready" in result.stdout
