from __future__ import annotations

import os
import time

from rebuild_job_record import (
    LIVENESS_POLL_SECONDS,
    RebuildJob,
    exclusive_job_record,
    read_job,
    write_job,
)

UNRECORDED_EXIT_STATUS = 1
CALLER_VARIABLES = ("CLAUDE_CODE_SESSION_ID", "REX_BLOCK", "HERDR_PANE_ID")


def caller() -> str | None:
    return next(
        (os.environ[name] for name in CALLER_VARIABLES if os.environ.get(name)), None
    )


def wait_for_own_request(job: RebuildJob) -> int:
    request = job.request_by_caller.get(caller(), job.latest_request)
    if job.is_running() and job.exit_status_of_request(request) is None:
        print("waiting for the first build that contains your request.", flush=True)
    while True:
        was_running = job.is_running()
        job = read_job() or job
        exit_status = job.exit_status_of_request(request)
        if exit_status is not None:
            with exclusive_job_record():
                write_job(read_job().answered(caller(), request))
            return exit_status
        if not was_running and not job.is_running():
            return job.exit_status or UNRECORDED_EXIT_STATUS
        time.sleep(LIVENESS_POLL_SECONDS)
