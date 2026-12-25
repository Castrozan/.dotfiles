import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REBUILD_DIRECTORY = Path(__file__).resolve().parents[2] / "scripts" / "rebuild"
JOB_CONTROL = REBUILD_DIRECTORY / "rebuild_job.py"
BASH = shutil.which("bash")
COMMAND_TIMEOUT_SECONDS = 20


@pytest.fixture
def job_environment(tmp_path):
    return {**os.environ, "XDG_STATE_HOME": str(tmp_path / "state")}


def fake_rebuild(tmp_path, body):
    executable = tmp_path / "fake-rebuild"
    executable.write_text(f"#!{BASH}\n{body}\n")
    executable.chmod(0o755)
    return str(executable)


def job_control(environment, *arguments):
    return subprocess.run(
        [sys.executable, str(JOB_CONTROL), *arguments],
        env=environment,
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )


def test_start_during_a_rebuild_builds_again_before_wait_reports_the_exit_status(
    tmp_path, job_environment
):
    release = tmp_path / "release"
    executable = fake_rebuild(
        tmp_path,
        f'echo "arguments: $*"; until [ -e {release} ]; do read -rt 0.05 _; done; exit 4',
    )

    started = job_control(job_environment, "start", executable, "boot", "--flag")
    running = job_control(job_environment, "status")
    second_start = job_control(job_environment, "start", executable)
    release.touch()
    waited = job_control(job_environment, "wait")
    finished = job_control(job_environment, "status")

    assert started.returncode == 0
    assert "rebuild status" in started.stdout
    assert "running for" in running.stdout
    assert second_start.returncode == 0
    assert "builds again when done" in second_start.stdout
    assert waited.returncode == 4
    assert "arguments: --foreground boot --flag\n" in waited.stdout
    assert "arguments: --foreground\n" in waited.stdout
    assert "failed with exit status 4" in finished.stdout


def test_inspecting_reports_no_rebuild_before_one_and_its_output_after(
    tmp_path, job_environment
):
    executable = fake_rebuild(tmp_path, "echo built; echo warned >&2")
    for action in ("status", "log", "wait", "cancel"):
        result = job_control(job_environment, action)
        assert result.returncode == 3, action
        assert "no rebuild" in result.stdout

    job_control(job_environment, "start", executable)
    waited = job_control(job_environment, "wait")
    logged = job_control(job_environment, "log")
    followed = job_control(job_environment, "log", "--follow")

    assert waited.returncode == 0
    assert "succeeded" in waited.stdout
    assert logged.stdout.split() == ["built", "warned"]
    assert followed.stdout.split() == ["built", "warned"]


def test_cancel_stops_the_rebuild_and_a_reused_pid_never_looks_like_one(
    tmp_path, job_environment
):
    child_marker = tmp_path / "child-survived"
    executable = fake_rebuild(
        tmp_path,
        f"({BASH} -c 'read -rt 3 _ <> <(:); touch {child_marker}') & wait",
    )

    job_control(job_environment, "start", executable)
    cancelled = job_control(job_environment, "cancel")
    waited = job_control(job_environment, "wait")
    cancelled_again = job_control(job_environment, "cancel")
    record_path = tmp_path / "state/dotfiles/rebuild-job/job.json"
    unfinished = {"supervisor_process_id": os.getpid(), "exit_status": None}
    record_path.write_text(json.dumps(json.loads(record_path.read_text()) | unfinished))
    crashed = job_control(job_environment, "status")

    assert cancelled.returncode == 0
    assert waited.returncode == 130
    assert cancelled_again.returncode == 3
    assert not child_marker.exists()
    assert "ended without a recorded exit status" in crashed.stdout
