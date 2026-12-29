from __future__ import annotations

import argparse
import sys
import time

import package_build
from rebuild_job_record import (
    LIVENESS_POLL_SECONDS,
    RebuildJob,
    describe,
    exclusive_job_record,
    job_log_path,
    read_job,
    write_job,
)
from rebuild_notice import (
    EVERY_OUTCOME_PREFIX,
    WATCHING_PREFIX,
    caller,
    tell_of_cancellation,
)
from rebuild_preemption import (
    activation_held_off,
    descendants,
    stop_processes,
    system_lock_holders,
)
from rebuild_source import is_already_live, is_being_built
from rebuild_supervisor import launch_supervisor
from rebuild_wait import UNRECORDED_EXIT_STATUS, wait_for_request
from set_aside import revision_set_aside

LOG_TAIL_LINE_COUNT = 40
CANCELLED_EXIT_STATUS = 130
NO_JOB_EXIT_STATUS = 3
STILL_SWITCHING_EXIT_STATUS = 4


def requester(options: argparse.Namespace) -> str | None:
    if options.watcher:
        return f"{WATCHING_PREFIX}{options.watcher}"
    if options.tell_me and caller():
        return f"{EVERY_OUTCOME_PREFIX}{caller()}"
    return caller()


def was_already_tried(job: RebuildJob, arguments: list[str]) -> bool:
    return job.exit_status is not None and is_being_built(arguments)


def request_rebuild(
    rebuild_executable: str, options: argparse.Namespace, arguments: list[str]
) -> int | None:
    with exclusive_job_record():
        job = read_job() or RebuildJob()
        if job.is_running():
            if is_being_built(arguments):
                request = job.covered_request
                print("a rebuild with your change is already running.")
            else:
                job = job.with_newer_request(arguments)
                request = job.latest_request
                print("your change joined the running rebuild.")
        elif options.if_new and was_already_tried(job, arguments):
            print("nothing new to rebuild.")
            return None
        elif job.exit_status == 0 and is_already_live(arguments):
            print(
                "your change is already live."
                if revision_set_aside() is None
                else "your change is live, or builds in the background and follows."
            )
            package_build.launch(rebuild_executable)
            return None
        else:
            job = launch_supervisor(rebuild_executable, job, arguments)
            request = job.latest_request
            print("rebuild started.")
        write_job(job.expected_by(requester(options), request))
        return request


def start(rebuild_executable: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="rebuild", add_help=False, allow_abbrev=False)
    parser.add_argument("--if-new", action="store_true")
    parser.add_argument("--tell-me", action="store_true")
    parser.add_argument("--watcher")
    options, backend_arguments = parser.parse_known_args(arguments)
    request = request_rebuild(rebuild_executable, options, backend_arguments)
    if request is None:
        return 0
    if options.watcher:
        return wait_for_request(read_job(), request)
    outcome = "how it ends" if options.tell_me else "only if it fails"
    print(f"You are done: it goes live by itself, and you are messaged {outcome}.")
    return 0


def status() -> int:
    packages = package_build.describe()
    if packages is not None:
        print(packages)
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


def cancel() -> int:
    with exclusive_job_record():
        job = read_job()
        rebuild_is_running = job is not None and job.is_running()
        with activation_held_off() as may_stop:
            if rebuild_is_running and not may_stop:
                print("the rebuild is already switching and ends in seconds.")
                return STILL_SWITCHING_EXIT_STATUS
            stopped = descendants(job.supervisor_process_id) if rebuild_is_running else []
            package_build_process_id = package_build.running_process_id()
            if package_build_process_id is not None:
                stopped += descendants(package_build_process_id)
            if stopped:
                stop_processes(stopped)
            leftovers = system_lock_holders()
            if leftovers:
                stop_processes(leftovers)
        served = []
        if rebuild_is_running:
            served = job.served_callers(job.latest_request)
            write_job(
                job.finished_with(CANCELLED_EXIT_STATUS).without_callers(served)
            )
    if not stopped and not leftovers:
        print("no rebuild is running.")
        return NO_JOB_EXIT_STATUS
    if system_lock_holders():
        print("something still holds the rebuild lock; run this again.")
        return UNRECORDED_EXIT_STATUS
    tell_of_cancellation(served)
    print("rebuild cancelled; the lock is free.")
    return 0


def main(argument_list: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="rebuild")
    actions = parser.add_subparsers(dest="action", required=True)
    start_parser = actions.add_parser("start")
    start_parser.add_argument("rebuild_executable")
    start_parser.add_argument("arguments", nargs=argparse.REMAINDER)
    actions.add_parser("status")
    actions.add_parser("log").add_argument("--follow", action="store_true")
    actions.add_parser("cancel")
    parsed = parser.parse_args(argument_list)
    if parsed.action == "start":
        return start(parsed.rebuild_executable, parsed.arguments)
    if parsed.action == "log":
        return log(parsed.follow)
    return {"status": status, "cancel": cancel}[parsed.action]()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
