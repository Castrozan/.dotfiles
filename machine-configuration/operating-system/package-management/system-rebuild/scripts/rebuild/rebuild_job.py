from __future__ import annotations

import argparse
import os
import signal
import sys
import time

from rebuild_job_record import (
    LIVENESS_POLL_SECONDS,
    RebuildJob,
    describe,
    exclusive_job_record,
    job_log_path,
    read_job,
    write_job,
)
from rebuild_source import is_already_live, is_being_built
from rebuild_supervisor import launch_supervisor
from rebuild_wait import UNRECORDED_EXIT_STATUS, caller, wait_for_own_request

LOG_TAIL_LINE_COUNT = 40
CANCELLED_EXIT_STATUS = 130
NO_JOB_EXIT_STATUS = 3
CANCEL_GRACE_SECONDS = 10.0


def start(rebuild_executable: str, arguments: list[str]) -> int:
    with exclusive_job_record():
        job = read_job() or RebuildJob()
        if job.is_running():
            if is_being_built(arguments):
                request = job.covered_request
                print("this exact source is already being built.")
            else:
                job = job.with_newer_request(arguments)
                request = job.latest_request
                print("rebuild requested with everything now in the checkout.")
        elif job.exit_status == 0 and is_already_live(arguments):
            request = job.covered_request
            print("this exact source is already live.")
        else:
            job = launch_supervisor(rebuild_executable, job, arguments)
            request = job.latest_request
            print(
                f"rebuild started in the background, pid {job.supervisor_process_id}."
            )
        write_job(job.expected_by(caller(), request))
    print_inspection_commands()
    return 0


def print_inspection_commands() -> None:
    print("  rebuild status   state and elapsed time")
    print("  rebuild log      last lines of output; --follow streams it")
    print("  rebuild wait     block until a build with your change ends, exit with its status")
    print("  rebuild cancel   stop it")
    print(f"  log file: {job_log_path()}")


def status() -> int:
    job = read_job()
    if job is None:
        print("no rebuild has been started through this command.")
        return NO_JOB_EXIT_STATUS
    print(f"rebuild {describe(job)}.")
    return 0


def log_tail() -> str:
    try:
        lines = job_log_path().read_text(errors="replace").splitlines()
    except FileNotFoundError:
        return ""
    return "\n".join(lines[-LOG_TAIL_LINE_COUNT:])


def log_is_complete(job: RebuildJob) -> bool:
    latest_job = read_job() or job
    return (
        latest_job.started_at_epoch_seconds != job.started_at_epoch_seconds
        or not latest_job.is_running()
    )


def stream_log_until_finished(job: RebuildJob) -> None:
    with open(job_log_path(), errors="replace") as log_file:
        while True:
            chunk = log_file.read()
            sys.stdout.write(chunk)
            sys.stdout.flush()
            if not chunk and log_is_complete(job):
                return
            if not chunk:
                time.sleep(LIVENESS_POLL_SECONDS)


def log(follow: bool) -> int:
    job = read_job()
    if job is None:
        return status()
    if follow:
        stream_log_until_finished(job)
        return 0
    print(log_tail())
    return 0


def wait() -> int:
    job = read_job()
    if job is None:
        return status()
    exit_status = wait_for_own_request(job)
    print(log_tail())
    verdict = "is active" if exit_status == 0 else "did not activate"
    print(f"your change {verdict}: rebuild exit status {exit_status}.")
    return exit_status


def process_group_ended(process_group_id: int) -> bool:
    deadline = time.monotonic() + CANCEL_GRACE_SECONDS
    while time.monotonic() < deadline:
        try:
            os.killpg(process_group_id, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            pass
        time.sleep(LIVENESS_POLL_SECONDS)
    return False


def cancel() -> int:
    with exclusive_job_record():
        job = read_job()
        if job is None or not job.is_running():
            print("no rebuild is running.")
            return NO_JOB_EXIT_STATUS
        os.killpg(job.supervisor_process_id, signal.SIGTERM)
        if not process_group_ended(job.supervisor_process_id):
            print("rebuild did not stop: part of it runs outside this user's reach.")
            return UNRECORDED_EXIT_STATUS
        write_job(job.finished_with(CANCELLED_EXIT_STATUS))
    print(f"rebuild cancelled after {job.elapsed_seconds()}s.")
    return 0


def main(argument_list: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="rebuild")
    actions = parser.add_subparsers(dest="action", required=True)
    start_parser = actions.add_parser("start")
    start_parser.add_argument("rebuild_executable")
    start_parser.add_argument("arguments", nargs=argparse.REMAINDER)
    actions.add_parser("status")
    actions.add_parser("log").add_argument("--follow", action="store_true")
    actions.add_parser("wait")
    actions.add_parser("cancel")
    parsed = parser.parse_args(argument_list)
    if parsed.action == "start":
        return start(parsed.rebuild_executable, parsed.arguments)
    if parsed.action == "log":
        return log(parsed.follow)
    return {"status": status, "wait": wait, "cancel": cancel}[parsed.action]()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
