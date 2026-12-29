from __future__ import annotations

import os
import subprocess
import sys
import time

import package_build
from package_update import pending_update
from rebuild_job_record import (
    LIVENESS_POLL_SECONDS,
    RebuildJob,
    exclusive_job_record,
    hold_supervisor_lock,
    job_log_path,
    read_job,
    write_job,
)
from rebuild_notice import WATCHING_PREFIX, tell_of_failure, tell_of_success
from rebuild_preemption import (
    PHASE_VARIABLE,
    begin_preparing,
    phase_path,
    should_supersede,
    stop_process_tree,
    stop_unless_activating,
)
from rebuild_source import (
    forget_unattended_failure,
    record_built_source,
    record_unattended_failure,
    source_fingerprint,
)
from set_aside import (
    can_leave_out,
    everything_is_included,
    is_committed,
    leave_out,
    live_system,
    record_live_source,
    revision_set_aside,
    snapshot,
    source_without_what_is_set_aside,
    take_waiting_callers,
)

REBUILD_TIMEOUT_SECONDS = 4 * 60 * 60
SET_ASIDE_AFTER_SECONDS = 90
SOURCE_VARIABLE = "REBUILD_SOURCE_REVISION"
TIMED_OUT_EXIT_STATUS = 124


def superseded_by_newer_request(build: subprocess.Popen) -> bool:
    with exclusive_job_record():
        job = read_job()
        if not should_supersede(job) or not stop_unless_activating(build):
            return False
        write_job(job.superseded())
        return True


def leave_out_requests(job: RebuildJob, wanted: str) -> RebuildJob:
    callers = job.served_callers(job.covered_request)
    leave_out(
        wanted, [name for name in callers if not name.startswith(WATCHING_PREFIX)]
    )
    return job.without_callers(callers)


def set_aside_by_newer_request(build: subprocess.Popen, wanted: str | None) -> bool:
    with exclusive_job_record():
        job = read_job()
        if (
            not job.has_newer_request()
            or job.arguments
            or job.newer_arguments
            or not can_leave_out(wanted)
            or not stop_unless_activating(build)
        ):
            return False
        write_job(leave_out_requests(job, wanted).set_aside())
        return True


def run_build(
    rebuild_executable: str,
    arguments: list[str],
    wanted: str | None,
    source: str | None,
) -> int | None:
    begin_preparing()
    build = subprocess.Popen(
        [rebuild_executable, "--foreground", *arguments],
        env={
            **os.environ,
            PHASE_VARIABLE: str(phase_path()),
            SOURCE_VARIABLE: source or "",
        },
    )
    started_at = time.monotonic()
    while time.monotonic() < started_at + REBUILD_TIMEOUT_SECONDS:
        try:
            return build.wait(timeout=LIVENESS_POLL_SECONDS)
        except subprocess.TimeoutExpired:
            if superseded_by_newer_request(build):
                print("Superseded: rebuilding with the newer work included.", flush=True)
                return None
            is_slow = time.monotonic() >= started_at + SET_ASIDE_AFTER_SECONDS
            if is_slow and set_aside_by_newer_request(build, wanted):
                print("Set aside: this goes on in the background.", flush=True)
                package_build.launch(rebuild_executable)
                return None
    stop_process_tree(build)
    return TIMED_OUT_EXIT_STATUS


def leaves_something_out(job: RebuildJob, wanted: str | None) -> bool:
    return (
        not job.arguments
        and revision_set_aside() is not None
        and can_leave_out(wanted)
    )


def finish_build(exit_status: int, wanted: str | None) -> tuple[RebuildJob, list[str]]:
    with exclusive_job_record():
        job = read_job()
        if wanted is not None:
            job = leave_out_requests(job, wanted)
        served = job.served_callers(job.covered_request)
        job = job.with_finished_build(exit_status).without_callers(served)
        write_job(job)
    return job, served


def rebuild_without_what_is_set_aside(
    rebuild_executable: str, job: RebuildJob, wanted: str
) -> RebuildJob:
    fingerprint = source_fingerprint(job.arguments)
    record_built_source(fingerprint, None)
    source = source_without_what_is_set_aside(wanted)
    exit_status = 0
    if source is not None:
        exit_status = run_build(rebuild_executable, job.arguments, wanted, source)
        if exit_status is None:
            return read_job()
    if source is None or exit_status != 0:
        print("This needs what is set aside, so it goes live with that.", flush=True)
        job, _ = finish_build(exit_status, wanted)
        record_built_source(source_fingerprint(job.arguments), live_system())
        return job
    if source_fingerprint(job.arguments) == fingerprint:
        record_built_source(fingerprint, live_system())
    record_live_source(wanted, source)
    job, served = finish_build(exit_status, None)
    forget_unattended_failure()
    tell_of_success(served, True)
    return job


def rebuild_everything(
    rebuild_executable: str, job: RebuildJob, wanted: str | None
) -> RebuildJob:
    fingerprint = source_fingerprint(job.arguments)
    record_built_source(fingerprint, None)
    source = wanted if not job.arguments and is_committed(wanted) else None
    exit_status = run_build(rebuild_executable, job.arguments, wanted, source)
    if exit_status is None:
        return read_job()
    served = take_waiting_callers()
    everything_is_included()
    if exit_status == 0:
        is_unchanged = source_fingerprint(job.arguments) == fingerprint
        if is_unchanged:
            record_built_source(fingerprint, live_system())
        if is_unchanged and not job.arguments:
            source = wanted
        record_live_source(source, source)
    job, newly_served = finish_build(exit_status, None)
    served += newly_served
    if exit_status == 0:
        forget_unattended_failure()
        tell_of_success(served, pending_update() is not None)
    elif not tell_of_failure(served, job_log_path()):
        record_unattended_failure(job_log_path())
    return job


def run_until_every_request_is_served(rebuild_executable: str) -> None:
    job = read_job()
    while job.exit_status is None:
        wanted = snapshot()
        rebuild = (
            rebuild_without_what_is_set_aside
            if leaves_something_out(job, wanted)
            else rebuild_everything
        )
        job = rebuild(rebuild_executable, job, wanted)


def supervise(rebuild_executable: str, record_is_written: int) -> None:
    os.setsid()
    os.read(record_is_written, 1)
    os.close(record_is_written)
    with open(job_log_path(), "wb") as log_file, open(os.devnull, "rb") as no_input:
        os.dup2(no_input.fileno(), sys.stdin.fileno())
        os.dup2(log_file.fileno(), sys.stdout.fileno())
        os.dup2(log_file.fileno(), sys.stderr.fileno())
        run_until_every_request_is_served(rebuild_executable)
        package_build.launch(rebuild_executable)
    os._exit(0)


def launch_supervisor(
    rebuild_executable: str, previous: RebuildJob, arguments: list[str]
) -> RebuildJob:
    sys.stdout.flush()
    supervisor_lock = hold_supervisor_lock()
    record_is_written, record_writer = os.pipe()
    supervisor_process_id = os.fork()
    if supervisor_process_id == 0:
        os.close(record_writer)
        supervise(rebuild_executable, record_is_written)
    os.close(record_is_written)
    job = previous.started_by(supervisor_process_id, arguments)
    write_job(job)
    os.close(record_writer)
    os.close(supervisor_lock)
    return job
