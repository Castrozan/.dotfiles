import os
import shutil
import subprocess
from pathlib import Path

import pytest

DURATION_REPORTER = (
    Path(__file__).resolve().parents[2] / "agent-tool-shell" / "command_duration.sh"
)
BASH = shutil.which("bash")


def run_command_under_parent_named(parent_name, command, tmp_path):
    parent = tmp_path / parent_name
    parent.write_text(f'#!{BASH}\n{BASH} -c "$1"\n')
    parent.chmod(0o755)
    return subprocess.run(
        [str(parent), command],
        env={**os.environ, "BASH_ENV": str(DURATION_REPORTER)},
        capture_output=True,
        text=True,
        timeout=20,
    )


@pytest.mark.parametrize("harness_name", ["claude", "opencode", "pi"])
def test_slow_command_under_a_harness_reports_duration_and_keeps_exit_status(
    harness_name, tmp_path
):
    result = run_command_under_parent_named(
        harness_name, "sleep 1.1; echo out; exit 7", tmp_path
    )
    assert result.returncode == 7
    assert result.stdout == "out\n"
    assert result.stderr.startswith("[took 1.")
    assert result.stderr.endswith("s]\n")


def test_fast_command_under_a_harness_reports_nothing(tmp_path):
    result = run_command_under_parent_named("claude", "echo out", tmp_path)
    assert (result.returncode, result.stdout, result.stderr) == (0, "out\n", "")


def test_slow_command_outside_a_harness_reports_nothing(tmp_path):
    result = run_command_under_parent_named("deploy-script", "sleep 1.1", tmp_path)
    assert (result.returncode, result.stderr) == (0, "")


def test_nested_script_under_a_harness_shell_reports_once(tmp_path):
    result = run_command_under_parent_named(
        "claude", f"{BASH} -c 'sleep 1.1'; true", tmp_path
    )
    assert result.stderr.count("[took") == 1
