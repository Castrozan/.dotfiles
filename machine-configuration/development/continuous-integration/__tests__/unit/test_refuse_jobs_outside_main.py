import signal
import subprocess
import sys
from pathlib import Path

import pytest

GUARD = Path(__file__).resolve().parents[2] / "scripts/refuse_jobs_outside_main.sh"
WORKER = "import subprocess, sys; sys.exit(subprocess.run(sys.argv[1:]).returncode)"
MAIN_JOB = {
    "FALLBACK_REPOSITORY": "owner/project",
    "FALLBACK_RUN": "7",
    "GITHUB_REPOSITORY": "owner/project",
    "GITHUB_RUN_ID": "7",
    "GITHUB_EVENT_NAME": "push",
    "GITHUB_REF": "refs/heads/main",
}


def worker_exit_code(job):
    worker = [sys.executable, "-c", WORKER, "/bin/bash", "-e", str(GUARD)]
    return subprocess.run(worker, env=job, check=False, timeout=30).returncode


def test_the_expected_main_job_goes_on():
    assert worker_exit_code(MAIN_JOB) == 0


@pytest.mark.parametrize(
    "difference",
    [
        {"GITHUB_REF": "refs/heads/feature"},
        {"GITHUB_REF": "refs/pull/3/merge"},
        {"GITHUB_EVENT_NAME": "pull_request"},
        {"GITHUB_EVENT_NAME": "pull_request_target"},
        {"GITHUB_RUN_ID": "8"},
        {"GITHUB_REPOSITORY": "stranger/project"},
    ],
)
def test_any_other_job_dies_with_its_worker(difference):
    assert worker_exit_code(MAIN_JOB | difference) == -signal.SIGKILL
