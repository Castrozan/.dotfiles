from __future__ import annotations

import fcntl
import os
import platform
import shutil
import signal
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from rebuild_job_record import RebuildJob, state_directory

PHASE_VARIABLE = "REBUILD_PHASE_FILE"
PREPARING = "preparing"
BUILDING = "building"
ACTIVATING = "activating"
SYSTEM_LOCK_PATH = "/tmp/dotfiles-rebuild.lock"
SUPERSEDABLE_SECONDS = 20
STOP_GRACE_SECONDS = 10
SETUID_WRAPPERS_DIRECTORY = "/run/wrappers/bin"


def phase_path() -> Path:
    return state_directory() / "phase"


def begin_preparing() -> None:
    phase_path().write_text(PREPARING)


def should_supersede(job: RebuildJob) -> bool:
    return (
        job.has_newer_request()
        and job.newer_request_at - job.oldest_unserved_request_at
        <= SUPERSEDABLE_SECONDS
    )


def descendants(root_process_id: int) -> list[int]:
    listing = subprocess.run(
        ["ps", "-Ao", "pid=,ppid="], capture_output=True, text=True, check=True
    ).stdout
    children: dict[int, list[int]] = {}
    for line in listing.splitlines():
        process_id, parent_id = map(int, line.split())
        children.setdefault(parent_id, []).append(process_id)
    found = [root_process_id]
    for process_id in found:
        found.extend(children.get(process_id, []))
    return found


def run_as_root(command: list[str]) -> str:
    sudo = shutil.which(
        "sudo", path=f"{SETUID_WRAPPERS_DIRECTORY}:{os.environ['PATH']}"
    )
    return subprocess.run(
        [sudo, "-n", *command],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=False,
    ).stdout


def signal_as_root(process_ids: list[int], signal_number: int) -> None:
    run_as_root(["kill", f"-{int(signal_number)}", *map(str, process_ids)])


def system_lock_holders() -> list[int]:
    if platform.system() == "Darwin":
        listing = run_as_root(["/usr/sbin/lsof", "-t", SYSTEM_LOCK_PATH])
        return [int(process_id) for process_id in listing.split()]
    listing = run_as_root(
        ["find", "/proc", "-maxdepth", "3", "-path", "/proc/[0-9]*/fd/*"]
        + ["-lname", SYSTEM_LOCK_PATH]
    )
    return sorted({int(path.split("/")[2]) for path in listing.split()})


def stop_processes(process_ids: list[int]) -> None:
    signal_as_root(process_ids, signal.SIGTERM)
    deadline = time.monotonic() + STOP_GRACE_SECONDS
    while time.monotonic() < deadline:
        if not still_running(process_ids):
            return
        time.sleep(0.05)
    signal_as_root(process_ids, signal.SIGKILL)


def stop_process_tree(build: subprocess.Popen) -> None:
    stop_processes(descendants(build.pid))
    build.wait()


def still_running(process_ids: list[int]) -> bool:
    listing = subprocess.run(
        ["ps", "-o", "stat=", "-p", ",".join(map(str, process_ids))],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    return any(not state.strip().startswith("Z") for state in listing.splitlines())


def stop_unless_activating(build: subprocess.Popen) -> bool:
    with open(phase_path(), "r+") as phase_file:
        fcntl.flock(phase_file, fcntl.LOCK_EX)
        if phase_file.read() != BUILDING:
            return False
        stop_process_tree(build)
        return True


@contextmanager
def activation_held_off() -> Iterator[bool]:
    phase_path().touch()
    with open(phase_path(), "r+") as phase_file:
        fcntl.flock(phase_file, fcntl.LOCK_EX)
        yield phase_file.read() != ACTIVATING
