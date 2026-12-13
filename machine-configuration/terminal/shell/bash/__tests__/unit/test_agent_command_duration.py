import os
import shutil
import subprocess
from pathlib import Path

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


def test_slow_command_under_every_harness_reports_duration_and_keeps_exit_status(
    tmp_path,
):
    for harness_name in ("claude", "opencode", "pi"):
        result = run_command_under_parent_named(
            harness_name, "sleep 1.1; echo out; exit 7", tmp_path
        )
        assert result.returncode == 7, harness_name
        assert result.stdout == "out\n", harness_name
        assert result.stderr.startswith("[took 1."), harness_name
        assert result.stderr.endswith("s]\n"), harness_name


def test_fast_command_and_command_outside_a_harness_report_nothing(tmp_path):
    fast = run_command_under_parent_named("claude", "echo out", tmp_path)
    outside = run_command_under_parent_named("deploy-script", "sleep 1.1", tmp_path)
    assert (fast.returncode, fast.stdout, fast.stderr) == (0, "out\n", "")
    assert (outside.returncode, outside.stderr) == (0, "")


def test_nested_script_under_a_harness_shell_reports_once(tmp_path):
    result = run_command_under_parent_named(
        "claude", f"{BASH} -c 'sleep 1.1'; true", tmp_path
    )
    assert result.stderr.count("[took") == 1
