from __future__ import annotations

import time
from dataclasses import dataclass

from rebuild_job_record import (
    LIVENESS_POLL_SECONDS,
    RebuildJob,
    another_build_is_requested,
    exclusive_job_record,
    read_job,
)

UNRECORDED_EXIT_STATUS = 1


@dataclass(frozen=True)
class AwaitedBuild:
    job: RebuildJob
    build_index: int

    def exit_status_in(self, latest_job: RebuildJob) -> int | None:
        if self.build_index < len(latest_job.build_exit_statuses):
            return latest_job.build_exit_statuses[self.build_index]
        if latest_job.exit_status is None and not latest_job.is_running():
            return UNRECORDED_EXIT_STATUS
        return latest_job.exit_status


def first_build_from_now(job: RebuildJob) -> AwaitedBuild:
    running_build_index = len(job.build_exit_statuses)
    if another_build_is_requested():
        announce(job, "waiting for the build requested during the running one.")
        return AwaitedBuild(job, running_build_index + 1)
    announce(job, "waiting for the running build.")
    return AwaitedBuild(job, running_build_index)


def awaited_build_in(
    job: RebuildJob, awaited_build: AwaitedBuild | None
) -> AwaitedBuild:
    if awaited_build is not None and job.is_same_run_as(awaited_build.job):
        return awaited_build
    return first_build_from_now(job)


def announce(job: RebuildJob, message: str) -> None:
    if job.is_running():
        print(message, flush=True)


def wait_for_first_build_from_now(job: RebuildJob) -> tuple[RebuildJob, int]:
    awaited_build = None
    while True:
        with exclusive_job_record():
            job = read_job() or job
            awaited_build = awaited_build_in(job, awaited_build)
            exit_status = awaited_build.exit_status_in(job)
        if exit_status is not None:
            return job, exit_status
        time.sleep(LIVENESS_POLL_SECONDS)
