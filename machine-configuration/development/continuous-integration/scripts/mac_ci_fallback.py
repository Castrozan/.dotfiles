import argparse
import contextlib
import fcntl
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import single_job_runner
from github_actions import GitHubActions

REPOSITORY = "Castrozan/avatar"
HOSTED_TRIES = 3
POLL_SECONDS = 30
POWER_QUERY_TIMEOUT_SECONDS = 10


def default_state_directory():
    return Path(os.environ["HOME"]) / ".local/state/mac-ci-fallback"


def fallback_label(run_id):
    return f"main-fallback-{run_id}"


def refuse_outside_main(run):
    if run["event"] != "push" or run["head_branch"] != "main":
        raise SystemExit(
            f"This machine only serves pushes to main; run {run['id']} is "
            f"{run['event']} on {run['head_branch']}."
        )


def refuse_replaced_run(github, run):
    newest = github.newest_push_to_main(run["workflow_id"])
    if newest["id"] != run["id"]:
        raise SystemExit(
            f"Retrying run {run['id']} would cancel the newer push to main; "
            f"use {newest['html_url']} instead."
        )


def wait_for_result(github, run_id, attempt):
    while True:
        run = github.run(run_id)
        if run["run_attempt"] >= attempt and run["status"] == "completed":
            return run
        time.sleep(POLL_SECONDS)


def job_is_waiting(github, run_id):
    label = fallback_label(run_id)
    return any(
        job["status"] == "queued" and label in job["labels"]
        for job in github.jobs(run_id)
    )


@contextlib.contextmanager
def only_one_run_served_here(state_directory):
    state_directory.mkdir(parents=True, exist_ok=True)
    with open(state_directory / "serving.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def serve_here(github, run_id, attempt, state_directory):
    def unfinished():
        run = github.run(run_id)
        return run["run_attempt"] < attempt or run["status"] != "completed"

    with only_one_run_served_here(state_directory):
        while unfinished():
            if job_is_waiting(github, run_id):
                single_job_runner.take_one_job(
                    github, run_id, fallback_label(run_id), state_directory, unfinished
                )
            else:
                time.sleep(POLL_SECONDS)
    return github.run(run_id)


def finish_try(github, run_id, attempt, state_directory):
    if attempt <= HOSTED_TRIES:
        return wait_for_result(github, run_id, attempt)
    return serve_here(github, run_id, attempt, state_directory)


def start_next_try(github, run):
    refuse_replaced_run(github, run)
    attempt = run["run_attempt"] + 1
    print(f"Try {attempt - 1}: {run['conclusion']}. Starting try {attempt}.")
    github.retry_failed_jobs(run["id"])
    return attempt


def unblock(github, run_id, state_directory):
    run = github.run(run_id)
    refuse_outside_main(run)
    served_here = False
    while run["conclusion"] != "success" and not served_here:
        attempt = run["run_attempt"]
        if run["status"] == "completed":
            attempt = start_next_try(github, run)
        run = finish_try(github, run_id, attempt, state_directory)
        served_here = attempt > HOSTED_TRIES
    print(f"Try {run['run_attempt']}: {run['conclusion']}. {run['html_url']}")
    return run["conclusion"] == "success"


def this_mac_is_plugged_in():
    power = subprocess.run(
        ["/usr/bin/pmset", "-g", "batt"],
        capture_output=True,
        text=True,
        check=True,
        timeout=POWER_QUERY_TIMEOUT_SECONDS,
    )
    return "'AC Power'" in power.stdout


def unfinished_jobs(github, run):
    return [
        job
        for job in github.jobs(run["id"])
        if job["conclusion"] in ("failure", "cancelled")
    ]


def failed_only_for_lack_of_a_machine(github, run):
    if run["status"] != "completed" or run["conclusion"] == "success":
        return False
    unfinished = unfinished_jobs(github, run)
    without_a_machine = [job for job in unfinished if github.never_got_a_machine(job)]
    failed = [job for job in unfinished if job["conclusion"] != "cancelled"]
    return bool(without_a_machine) and all(job in without_a_machine for job in failed)


def advance(github, run_id, state_directory):
    run = github.run(run_id)
    refuse_outside_main(run)
    if not failed_only_for_lack_of_a_machine(github, run):
        return
    if run["run_attempt"] >= HOSTED_TRIES and not this_mac_is_plugged_in():
        print(f"On battery, so this Mac does not serve {run['html_url']}")
        return
    attempt = start_next_try(github, run)
    if attempt > HOSTED_TRIES:
        run = serve_here(github, run_id, attempt, state_directory)
        print(f"Try {attempt}: {run['conclusion']}. {run['html_url']}")


def main():
    parser = argparse.ArgumentParser(
        description="Retry a failed run of main on GitHub's machines up to three "
        "tries, then run its waiting Mac jobs on this Mac, one at a time."
    )
    parser.add_argument("run", type=int, help="number of the GitHub Actions run")
    parser.add_argument("--repository", default=REPOSITORY)
    options = parser.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    github = GitHubActions(options.repository)
    sys.exit(0 if unblock(github, options.run, default_state_directory()) else 1)


if __name__ == "__main__":
    main()
