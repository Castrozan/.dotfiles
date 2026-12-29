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
from rebuild_notice import tell_of_failure, tell_of_success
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
    live_system,
    record_built_source,
    record_unattended_failure,
    source_fingerprint,
)

REBUILD_TIMEOUT_SECONDS = 4 * 60 * 60
TIMED_OUT_EXIT_STATUS = 124


def superseded_by_newer_request(build: subprocess.Popen) -> bool:
    with exclusive_job_record():
        job = read_job()
        if not should_supersede(job) or not stop_unless_activating(build):
            return False
        write_job(job.superseded())
        return True


def run_build(rebuild_executable: str, arguments: list[str]) -> int | None:
    begin_preparing()
    build = subprocess.Popen(
        [rebuild_executable, "--foreground", *arguments],
        env={**os.environ, PHASE_VARIABLE: str(phase_path())},
    )
    deadline = time.monotonic() + REBUILD_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        try:
            return build.wait(timeout=LIVENESS_POLL_SECONDS)
        except subprocess.TimeoutExpired:
            if superseded_by_newer_request(build):
                return None
    stop_process_tree(build)
    return TIMED_OUT_EXIT_STATUS


def run_until_every_request_is_served(rebuild_executable: str) -> None:
    job = read_job()
    while job.exit_status is None:
        fingerprint = source_fingerprint(job.arguments)
        record_built_source(fingerprint, None)
        exit_status = run_build(rebuild_executable, job.arguments)
        if exit_status is None:
            print("Superseded: rebuilding with the newer work included.", flush=True)
            job = read_job()
            continue
        if exit_status == 0 and source_fingerprint(job.arguments) == fingerprint:
            record_built_source(fingerprint, live_system())
        with exclusive_job_record():
            finished = read_job()
            served = finished.served_callers(finished.covered_request)
            job = finished.with_finished_build(exit_status).without_callers(served)
            write_job(job)
        if exit_status == 0:
            forget_unattended_failure()
            tell_of_success(served, pending_update() is not None)
        elif not tell_of_failure(served, job_log_path()):
            record_unattended_failure(job_log_path())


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
