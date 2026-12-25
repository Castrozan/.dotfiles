from __future__ import annotations

import fcntl
import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

JOB_RECORD_NAME = "job.json"
JOB_LOCK_NAME = "job.lock"
JOB_LOG_NAME = "rebuild.log"
REQUESTED_BUILD_NAME = "requested-build.json"
SUPERVISOR_LOCK_NAME = "supervisor.lock"
LIVENESS_POLL_SECONDS = 0.5


@dataclass(frozen=True)
class RebuildJob:
    supervisor_process_id: int
    started_at_epoch_seconds: float
    arguments: list[str]
    exit_status: int | None = None
    finished_at_epoch_seconds: float | None = None
    build_exit_statuses: list[int] = field(default_factory=list)

    def is_running(self) -> bool:
        return self.exit_status is None and supervisor_is_alive()

    def elapsed_seconds(self) -> int:
        finished_at = self.finished_at_epoch_seconds or time.time()
        return int(finished_at - self.started_at_epoch_seconds)

    def is_same_run_as(self, other: RebuildJob) -> bool:
        return (self.supervisor_process_id, self.started_at_epoch_seconds) == (
            other.supervisor_process_id,
            other.started_at_epoch_seconds,
        )

    def with_ended_build(self, exit_status: int) -> RebuildJob:
        return replace(
            self, build_exit_statuses=[*self.build_exit_statuses, exit_status]
        )

    def finished_with(self, exit_status: int) -> RebuildJob:
        return replace(
            self, exit_status=exit_status, finished_at_epoch_seconds=time.time()
        )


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
        return RebuildJob(
            **json.loads((state_directory() / JOB_RECORD_NAME).read_text())
        )
    except FileNotFoundError:
        return None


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


def request_another_build(arguments: list[str]) -> None:
    (state_directory() / REQUESTED_BUILD_NAME).write_text(json.dumps(arguments))


def another_build_is_requested() -> bool:
    return (state_directory() / REQUESTED_BUILD_NAME).exists()


def take_requested_build() -> list[str] | None:
    request_path = state_directory() / REQUESTED_BUILD_NAME
    try:
        arguments = json.loads(request_path.read_text())
    except FileNotFoundError:
        return None
    request_path.unlink()
    return arguments


def describe(job: RebuildJob) -> str:
    if job.is_running():
        return f"running for {job.elapsed_seconds()}s, pid {job.supervisor_process_id}"
    if job.exit_status is None:
        return "ended without a recorded exit status"
    verdict = "succeeded" if job.exit_status == 0 else "failed"
    return (
        f"{verdict} with exit status {job.exit_status} after {job.elapsed_seconds()}s"
    )
