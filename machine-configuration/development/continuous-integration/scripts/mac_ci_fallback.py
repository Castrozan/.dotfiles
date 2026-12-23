import argparse
import os
import sys
import time
from pathlib import Path

import single_job_runner
from github_actions import GitHubActions

HOSTED_TRIES = 3
POLL_SECONDS = 30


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


def serve_here(github, run_id, attempt, state_directory):
    def unfinished():
        run = github.run(run_id)
        return run["run_attempt"] < attempt or run["status"] != "completed"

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


def main():
    parser = argparse.ArgumentParser(
        description="Retry a failed run of main on GitHub's machines up to three "
        "tries, then run its waiting Mac jobs on this Mac, one at a time."
    )
    parser.add_argument("run", type=int, help="number of the GitHub Actions run")
    parser.add_argument("--repository", default="Castrozan/avatar")
    options = parser.parse_args()
    state_directory = Path(os.environ["HOME"]) / ".local/state/mac-ci-fallback"
    succeeded = unblock(GitHubActions(options.repository), options.run, state_directory)
    sys.exit(0 if succeeded else 1)


if __name__ == "__main__":
    main()
