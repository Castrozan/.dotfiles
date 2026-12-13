from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path

JOB_RECORD_NAME = "job.json"
JOB_LOG_NAME = "rebuild.log"


@dataclass(frozen=True)
class RebuildJob:
    supervisor_process_id: int
    started_at_epoch_seconds: float
    arguments: list[str]
    exit_status: int | None = None
    finished_at_epoch_seconds: float | None = None

    def is_running(self) -> bool:
        return self.exit_status is None and process_is_alive(self.supervisor_process_id)

    def elapsed_seconds(self) -> int:
        finished_at = self.finished_at_epoch_seconds or time.time()
        return int(finished_at - self.started_at_epoch_seconds)

    def finished_with(self, exit_status: int) -> RebuildJob:
        return RebuildJob(
            **{
                **asdict(self),
                "exit_status": exit_status,
                "finished_at_epoch_seconds": time.time(),
            }
        )


def process_is_alive(process_id: int) -> bool:
    try:
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def state_directory() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local/state")
    return Path(state_home) / "dotfiles" / "rebuild-job"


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


def describe(job: RebuildJob) -> str:
    if job.is_running():
        return f"running for {job.elapsed_seconds()}s, pid {job.supervisor_process_id}"
    if job.exit_status is None:
        return "ended without a recorded exit status"
    verdict = "succeeded" if job.exit_status == 0 else "failed"
    return (
        f"{verdict} with exit status {job.exit_status} after {job.elapsed_seconds()}s"
    )
