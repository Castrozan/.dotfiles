from __future__ import annotations

import argparse
import os
import signal
import sys
import time

from rebuild_job_record import (
    RebuildJob,
    describe,
    exclusive_job_record,
    job_log_path,
    read_job,
    request_another_build,
    take_requested_build,
    write_job,
)
from rebuild_supervisor import launch_supervisor

LOG_TAIL_LINE_COUNT = 40
LIVENESS_POLL_SECONDS = 0.5
CANCELLED_EXIT_STATUS = 130
UNRECORDED_EXIT_STATUS = 1
NO_JOB_EXIT_STATUS = 3
CANCEL_GRACE_SECONDS = 10.0


def start(rebuild_executable: str, arguments: list[str]) -> int:
    with exclusive_job_record():
        running_job = read_job()
        if running_job is not None and running_job.is_running():
            request_another_build(arguments)
            print(
                f"rebuild already {describe(running_job)}; it builds again when done."
            )
        else:
            take_requested_build()
            supervisor_process_id = launch_supervisor(rebuild_executable, arguments)
            print(f"rebuild started in the background, pid {supervisor_process_id}.")
    print_inspection_commands()
    return 0


def print_inspection_commands() -> None:
    print("  rebuild status   state and elapsed time")
    print("  rebuild log      last lines of output; --follow streams it")
    print("  rebuild wait     block until it ends, exit with its status")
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
    return read_job() != job or not job.is_running()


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


def ended_without_a_verdict(job: RebuildJob) -> bool:
    with exclusive_job_record():
        return read_job() == job and not job.is_running()


def settled_job(job: RebuildJob) -> RebuildJob:
    while job.exit_status is None and not ended_without_a_verdict(job):
        time.sleep(LIVENESS_POLL_SECONDS)
        job = read_job() or job
    return job


def wait() -> int:
    recorded_job = read_job()
    if recorded_job is None:
        return status()
    job = settled_job(recorded_job)
    print(log_tail())
    print(f"rebuild {describe(job)}.")
    return UNRECORDED_EXIT_STATUS if job.exit_status is None else job.exit_status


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
        take_requested_build()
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
