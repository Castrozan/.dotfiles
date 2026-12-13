import fcntl
import shutil
import time
from pathlib import Path
from typing import IO

CARGO_BUILD_LOCK_PATTERNS = (".cargo-lock", "*/.cargo-lock", "*/*/.cargo-lock")
SECONDS_BETWEEN_LOCK_ATTEMPTS = 5


def lock_against_running_builds(build_output: Path) -> list[IO] | None:
    held_locks: list[IO] = []
    for pattern in CARGO_BUILD_LOCK_PATTERNS:
        for lock_path in build_output.glob(pattern):
            try:
                lock_file = lock_path.open()
                held_locks.append(lock_file)
                fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                release_locks(held_locks)
                return None
    return held_locks


def release_locks(held_locks: list[IO]) -> None:
    for lock_file in held_locks:
        lock_file.close()


def remove_once_no_build_runs(build_output: Path, longest_wait_seconds: float) -> bool:
    deadline = time.monotonic() + longest_wait_seconds
    while True:
        held_locks = lock_against_running_builds(build_output)
        if held_locks is not None:
            shutil.rmtree(build_output, ignore_errors=True)
            release_locks(held_locks)
            return True
        if time.monotonic() >= deadline:
            print(f"kept {build_output}: a build still holds it")
            return False
        time.sleep(SECONDS_BETWEEN_LOCK_ATTEMPTS)
