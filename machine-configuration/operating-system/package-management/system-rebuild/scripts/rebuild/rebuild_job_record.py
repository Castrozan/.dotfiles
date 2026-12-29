from __future__ import annotations

import fcntl
import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

JOB_RECORD_NAME = "current-rebuild.json"
JOB_LOCK_NAME = "job.lock"
JOB_LOG_NAME = "rebuild.log"
SUPERVISOR_LOCK_NAME = "supervisor.lock"
LIVENESS_POLL_SECONDS = 0.5
REMEMBERED_ENTRIES = 50


@dataclass(frozen=True)
class FinishedBuild:
    covered_request: int
    exit_status: int


@dataclass(frozen=True)
class RebuildJob:
    supervisor_process_id: int = 0
    started_at_epoch_seconds: float = 0.0
    arguments: list[str] = field(default_factory=list)
    exit_status: int | None = None
    finished_at_epoch_seconds: float | None = None
    latest_request: int = 0
    covered_request: int = 0
    oldest_unserved_request_at: float = 0.0
    newer_request_at: float | None = None
    newer_arguments: list[str] = field(default_factory=list)
    superseded_builds: int = 0
    request_by_caller: dict[str, int] = field(default_factory=dict)
    finished_builds: list[FinishedBuild] = field(default_factory=list)

    def is_running(self) -> bool:
        return self.exit_status is None and supervisor_is_alive()

    def elapsed_seconds(self) -> int:
        finished_at = self.finished_at_epoch_seconds or time.time()
        return int(finished_at - self.started_at_epoch_seconds)

    def has_newer_request(self) -> bool:
        return self.newer_request_at is not None

    def started_by(self, supervisor_process_id: int, arguments: list[str]) -> RebuildJob:
        now = time.time()
        return replace(
            self,
            supervisor_process_id=supervisor_process_id,
            started_at_epoch_seconds=now,
            arguments=arguments,
            exit_status=None,
            finished_at_epoch_seconds=None,
            latest_request=self.latest_request + 1,
            covered_request=self.latest_request + 1,
            oldest_unserved_request_at=now,
            newer_request_at=None,
            newer_arguments=[],
            superseded_builds=0,
            request_by_caller={},
        )

    def with_newer_request(self, arguments: list[str]) -> RebuildJob:
        return replace(
            self,
            latest_request=self.latest_request + 1,
            newer_request_at=self.newer_request_at or time.time(),
            newer_arguments=combined_arguments(self.newer_arguments, arguments)
            if self.has_newer_request()
            else arguments,
        )

    def expected_by(self, caller: str | None, request: int) -> RebuildJob:
        if caller is None:
            return self
        others = {
            name: number
            for name, number in self.request_by_caller.items()
            if name != caller
        }
        recent = dict(list(others.items())[1 - REMEMBERED_ENTRIES :])
        return replace(self, request_by_caller={**recent, caller: request})

    def served_callers(self, covered_request: int) -> list[str]:
        return [
            name
            for name, number in self.request_by_caller.items()
            if number <= covered_request
        ]

    def without_callers(self, names: list[str]) -> RebuildJob:
        return replace(
            self,
            request_by_caller={
                name: number
                for name, number in self.request_by_caller.items()
                if name not in names
            },
        )

    def covering_every_request(self) -> RebuildJob:
        return replace(
            self,
            covered_request=self.latest_request,
            newer_request_at=None,
            newer_arguments=[],
        )

    def superseded(self) -> RebuildJob:
        return replace(
            self.covering_every_request(),
            arguments=combined_arguments(self.arguments, self.newer_arguments),
            superseded_builds=self.superseded_builds + 1,
        )

    def set_aside(self) -> RebuildJob:
        return replace(
            self.covering_every_request(),
            arguments=self.newer_arguments,
            oldest_unserved_request_at=self.newer_request_at,
        )

    def with_finished_build(self, exit_status: int) -> RebuildJob:
        finished = FinishedBuild(self.covered_request, exit_status)
        job = replace(
            self,
            finished_builds=[*self.finished_builds[1 - REMEMBERED_ENTRIES :], finished],
        )
        if not self.has_newer_request():
            return job.finished_with(exit_status)
        return replace(
            job.covering_every_request(),
            arguments=self.newer_arguments,
            oldest_unserved_request_at=self.newer_request_at,
        )

    def finished_with(self, exit_status: int) -> RebuildJob:
        return replace(
            self, exit_status=exit_status, finished_at_epoch_seconds=time.time()
        )

    def exit_status_of_request(self, request: int) -> int | None:
        return next(
            (
                build.exit_status
                for build in self.finished_builds
                if build.covered_request >= request
            ),
            None,
        )


def combined_arguments(first: list[str], second: list[str]) -> list[str]:
    return first if first == second else []


def state_directory() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local/state")
    return Path(state_home) / "dotfiles" / "rebuild-job"


def hold_supervisor_lock() -> int:
    lock_descriptor = os.open(
        state_directory() / SUPERVISOR_LOCK_NAME, os.O_WRONLY | os.O_CREAT, 0o600
    )
    fcntl.flock(lock_descriptor, fcntl.LOCK_EX)
    return lock_descriptor


def supervisor_is_alive() -> bool:
    try:
        lock_descriptor = os.open(state_directory() / SUPERVISOR_LOCK_NAME, os.O_RDONLY)
    except FileNotFoundError:
        return False
    try:
        fcntl.flock(lock_descriptor, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    finally:
        os.close(lock_descriptor)
    return False


def job_log_path() -> Path:
    return state_directory() / JOB_LOG_NAME


def read_job() -> RebuildJob | None:
    try:
        recorded = json.loads((state_directory() / JOB_RECORD_NAME).read_text())
    except FileNotFoundError:
        return None
    finished_builds = [
        FinishedBuild(**build) for build in recorded.pop("finished_builds")
    ]
    return RebuildJob(**recorded, finished_builds=finished_builds)


def write_job(job: RebuildJob) -> None:
    record_path = state_directory() / JOB_RECORD_NAME
    pending_path = record_path.with_suffix(f".{os.getpid()}.pending")
    pending_path.write_text(json.dumps(asdict(job)))
    pending_path.replace(record_path)


@contextmanager
def exclusive_job_record() -> Iterator[None]:
    state_directory().mkdir(parents=True, exist_ok=True)
    with open(state_directory() / JOB_LOCK_NAME, "w") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)


def describe(job: RebuildJob) -> str:
    if job.is_running():
        superseded = (
            f", {job.superseded_builds} older builds superseded"
            if job.superseded_builds
            else ""
        )
        return (
            f"running for {job.elapsed_seconds()}s, "
            f"pid {job.supervisor_process_id}{superseded}"
        )
    if job.exit_status is None:
        return "ended without a recorded exit status"
    verdict = "succeeded" if job.exit_status == 0 else "failed"
    return (
        f"{verdict} with exit status {job.exit_status} after {job.elapsed_seconds()}s"
    )
