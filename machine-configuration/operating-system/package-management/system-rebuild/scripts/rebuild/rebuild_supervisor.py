from __future__ import annotations

import os
import subprocess
import sys
import time

from rebuild_job_record import (
    RebuildJob,
    exclusive_job_record,
    hold_supervisor_lock,
    job_log_path,
    take_requested_build,
    write_job,
)
from rebuild_source import live_system, record_built_source, source_fingerprint

REBUILD_TIMEOUT_SECONDS = 4 * 60 * 60
TIMED_OUT_EXIT_STATUS = 124


def run_build(rebuild_executable: str, arguments: list[str]) -> int:
    try:
        return subprocess.call(
            [rebuild_executable, "--foreground", *arguments],
            timeout=REBUILD_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return TIMED_OUT_EXIT_STATUS


def run_every_requested_build(rebuild_executable: str, job: RebuildJob) -> None:
    arguments: list[str] | None = job.arguments
    while arguments is not None:
        fingerprint = source_fingerprint(arguments)
        record_built_source(fingerprint, None)
        exit_status = run_build(rebuild_executable, arguments)
        if exit_status == 0 and source_fingerprint(arguments) == fingerprint:
            record_built_source(fingerprint, live_system())
        with exclusive_job_record():
            job = job.with_ended_build(exit_status)
            arguments = take_requested_build()
            write_job(job.finished_with(exit_status) if arguments is None else job)
        if arguments is not None:
            print(
                "Another rebuild was requested meanwhile; building again.", flush=True
            )


def supervise(rebuild_executable: str, job: RebuildJob, record_is_written: int) -> None:
    os.setsid()
    os.read(record_is_written, 1)
    os.close(record_is_written)
    with open(job_log_path(), "wb") as log_file, open(os.devnull, "rb") as no_input:
        os.dup2(no_input.fileno(), sys.stdin.fileno())
        os.dup2(log_file.fileno(), sys.stdout.fileno())
        os.dup2(log_file.fileno(), sys.stderr.fileno())
    run_every_requested_build(rebuild_executable, job)
    os._exit(0)


def launch_supervisor(rebuild_executable: str, arguments: list[str]) -> int:
    sys.stdout.flush()
    supervisor_lock = hold_supervisor_lock()
    started_at = time.time()
    record_is_written, record_writer = os.pipe()
    supervisor_process_id = os.fork()
    if supervisor_process_id == 0:
        os.close(record_writer)
        supervise(
            rebuild_executable,
            RebuildJob(os.getpid(), started_at, arguments),
            record_is_written,
        )
    os.close(record_is_written)
    write_job(RebuildJob(supervisor_process_id, started_at, arguments))
    os.close(record_writer)
    os.close(supervisor_lock)
    return supervisor_process_id
