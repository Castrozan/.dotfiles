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
from rebuild_notice import (
    CALLER_VARIABLES,
    machine,
    quoted_errors,
    tell_lucas,
    tell_of_failure,
)
from set_aside import (
    SET_ASIDE_NAME,
    failed_revision,
    revision_set_aside,
    take_waiting_callers,
    try_newer_source,
    update_record,
)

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
    revision = revision_set_aside()
    if revision is not None and revision == failed_revision():
        return f"a slow change failed to build and stays off. log: {log_path()}"
    wanted = pending_update()
    if wanted is None and revision is None:
        return None
    if wanted and record.get("failed") == package_set_identity(wanted):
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


def run_background_build(rebuild_executable: str, source: str | None) -> int:
    with open(log_path(), "wb") as log_file:
        return subprocess.run(
            [rebuild_executable, "--build-packages"],
            env={**os.environ, "REBUILD_SOURCE_REVISION": source or ""},
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=log_file,
            check=False,
        ).returncode


def started_record() -> dict:
    record = {
        "failed": read_record().get("failed"),
        "process_id": os.getpid(),
        "started_at": time.time(),
    }
    write_record(record)
    return record


def report_set_aside_failure(record: dict, revision: str) -> None:
    is_first_failure = failed_revision() is None
    callers = take_waiting_callers()
    update_record(SET_ASIDE_NAME, failed_revision=revision)
    if (callers or is_first_failure) and not tell_of_failure(callers, log_path()):
        write_record({**record, "failed": revision})


def build_what_is_set_aside(rebuild_executable: str) -> bool:
    if revision_set_aside() == failed_revision() and not try_newer_source():
        return False
    while (revision := revision_set_aside()) is not None:
        record = started_record()
        exit_status = run_background_build(rebuild_executable, revision)
        if revision_set_aside() != revision:
            continue
        if exit_status != 0:
            report_set_aside_failure(record, revision)
            return False
        write_record({**record, "failed": None})
        update_record(SET_ASIDE_NAME, is_built=True)
        return True
    return False


def build_pending_packages(rebuild_executable: str) -> bool:
    if revision_set_aside() is not None:
        return build_what_is_set_aside(rebuild_executable)
    wanted = pending_update()
    if wanted is None:
        return False
    record = started_record()
    if run_background_build(rebuild_executable, None) != 0:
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
