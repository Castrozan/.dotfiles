import contextlib
import datetime
import fcntl
import os
import time
from pathlib import Path

import single_job_runner

REPOSITORY = "Castrozan/avatar"
HOSTED_WAIT_SECONDS = 300
PAUSE_BETWEEN_RUNNERS_SECONDS = 15
RUNNER_COMMANDS = {
    "macos-latest": single_job_runner.on_this_mac,
    "ubuntu-latest": single_job_runner.on_the_linux_machine,
}


def default_state_directory():
    return Path(os.environ["HOME"]) / ".local/state/mac-ci-fallback"


def served_label(job):
    return next((label for label in job["labels"] if label in RUNNER_COMMANDS), None)


def wait_for_a_hosted_machine(job):
    queued_at = datetime.datetime.fromisoformat(job["created_at"]).timestamp()
    time.sleep(max(0, queued_at + HOSTED_WAIT_SECONDS - time.time()))


@contextlib.contextmanager
def only_one_job_served_here(state_directory, label):
    state_directory.mkdir(parents=True, exist_ok=True)
    with open(state_directory / f"serving-{label}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def serve(github, job, state_directory):
    if not github.is_pushed_to_main(job):
        return
    label = served_label(job)
    wait_for_a_hosted_machine(job)
    with only_one_job_served_here(state_directory, label):
        while github.job(job["id"])["status"] == "queued":
            print(f"Serving {job['html_url']}, queued since {job['created_at']}")
            single_job_runner.take_one_job(
                github, job["id"], label, state_directory, RUNNER_COMMANDS[label]
            )
            time.sleep(PAUSE_BETWEEN_RUNNERS_SECONDS)
