from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from package_update import (
    READY_LOCK_NAME,
    package_set_identity,
    pending_update,
    write_lock,
)
from rebuild_job_record import state_directory
from rebuild_notice import CALLER_VARIABLES, machine, quoted_errors, tell_lucas

BUILD_LOCK_NAME = "package-build.lock"
BUILD_RECORD_NAME = "package-build.json"
BUILD_LOG_NAME = "package-build.log"


def log_path() -> Path:
    return state_directory() / BUILD_LOG_NAME


def read_record() -> dict:
    try:
        return json.loads((state_directory() / BUILD_RECORD_NAME).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def write_record(record: dict) -> None:
    (state_directory() / BUILD_RECORD_NAME).write_text(json.dumps(record))


def try_to_hold_build_lock() -> int | None:
    descriptor = os.open(
        state_directory() / BUILD_LOCK_NAME, os.O_WRONLY | os.O_CREAT, 0o600
    )
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(descriptor)
        return None
    return descriptor


def running_process_id() -> int | None:
    descriptor = try_to_hold_build_lock()
    if descriptor is None:
        return read_record().get("process_id")
    os.close(descriptor)
    return None


def describe() -> str | None:
    record = read_record()
    if running_process_id() is not None:
        elapsed = int(time.time() - record["started_at"])
        return (
            f"changed packages have been building in the background for {elapsed}s; "
            "changes go live without them, and they switch on when ready."
        )
    wanted = pending_update()
    if wanted is None:
        return None
    if record.get("failed") == package_set_identity(wanted):
        return f"changed packages failed to build and stay off. log: {log_path()}"
    return "changed packages are waiting and build after the next rebuild."


def launch(rebuild_executable: str) -> None:
    subprocess.Popen(
        [sys.executable, __file__, rebuild_executable],
        env={
            name: value
            for name, value in os.environ.items()
            if name not in CALLER_VARIABLES
        },
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def report_failure(record: dict, identity: str) -> None:
    write_record({**record, "failed": identity})
    if record.get("failed") != identity:
        tell_lucas(
            f"The changed packages failed to build on {machine()}, so it keeps the ones "
            "it runs. Other changes still go live. The steward looks at it."
            f"\n{quoted_errors(log_path())}\nWhole log: {log_path()}"
        )


def build_pending_packages(rebuild_executable: str) -> bool:
    wanted = pending_update()
    if wanted is None:
        return False
    record = {
        "failed": read_record().get("failed"),
        "process_id": os.getpid(),
        "started_at": time.time(),
    }
    write_record(record)
    with open(log_path(), "wb") as log_file:
        exit_status = subprocess.run(
            [rebuild_executable, "--build-packages"],
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=log_file,
            check=False,
        ).returncode
    if exit_status != 0:
        report_failure(record, package_set_identity(wanted))
        return False
    write_record({**record, "failed": None})
    write_lock(READY_LOCK_NAME, wanted)
    return True


def main(rebuild_executable: str) -> int:
    build_lock = try_to_hold_build_lock()
    if build_lock is None:
        return 0
    packages_are_ready = build_pending_packages(rebuild_executable)
    os.close(build_lock)
    if packages_are_ready:
        return subprocess.run([rebuild_executable], check=False).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
