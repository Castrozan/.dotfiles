import fcntl
import json
import os
from contextlib import ExitStack
from pathlib import Path

from launch_history_files import history_directory as history_directory
from launch_history_files import open_history_directory, open_history_file

HISTORY_FILE_BYTES = 16 * 1024 * 1024
HISTORY_FILE_COUNT = 4


def _history_name(generation: int) -> str:
    return f"launch-{generation}.jsonl"


def _trim_partial_record(descriptor: int) -> int:
    end = os.fstat(descriptor).st_size
    while end:
        start = max(0, end - 65536)
        last_newline = os.pread(descriptor, end - start, start).rfind(b"\n")
        if last_newline >= 0:
            end = start + last_newline + 1
            break
        end = start
    os.ftruncate(descriptor, end)
    return end


class LaunchHistory:
    def __init__(self, directory: Path, reader_uid: int):
        self.directory = directory
        self.reader_uid = reader_uid

    def __enter__(self):
        with ExitStack() as resources:
            self.directory_fd = open_history_directory(self.directory, create=True)
            resources.callback(os.close, self.directory_fd)
            writer_lock = open_history_file(self.directory_fd, "writer.lock", 0o600, 0)
            resources.callback(os.close, writer_lock)
            fcntl.flock(writer_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.snapshot_lock = open_history_file(
                self.directory_fd, "snapshot.lock", 0o400, self.reader_uid
            )
            resources.callback(os.close, self.snapshot_lock)
            self.active = None
            resources.callback(self._close_active)
            self.resources = resources.pop_all()
        return self

    def __exit__(self, *exception):
        self.resources.close()

    def _rotate(self):
        for generation in range(HISTORY_FILE_COUNT - 1, 0, -1):
            try:
                os.replace(
                    _history_name(generation - 1),
                    _history_name(generation),
                    src_dir_fd=self.directory_fd,
                    dst_dir_fd=self.directory_fd,
                )
            except FileNotFoundError:
                continue

    def _close_active(self):
        if self.active is not None:
            os.close(self.active)
            self.active = None

    def _open_active(self):
        self.active = open_history_file(
            self.directory_fd, _history_name(0), 0o400, self.reader_uid
        )
        self.size = _trim_partial_record(self.active)
        os.lseek(self.active, self.size, os.SEEK_SET)

    def _ensure_capacity(self, size: int):
        if self.active is None:
            self._open_active()
        if self.size + size > HISTORY_FILE_BYTES:
            self._close_active()
            self._rotate()
            self._open_active()

    def append(self, record: dict) -> None:
        serialized = json.dumps(record, separators=(",", ":"), allow_nan=False)
        line = (serialized + "\n").encode()
        if len(line) > HISTORY_FILE_BYTES:
            raise ValueError("launch history record exceeds file limit")
        fcntl.flock(self.snapshot_lock, fcntl.LOCK_EX)
        try:
            self._ensure_capacity(len(line))
            remaining = memoryview(line)
            while remaining:
                remaining = remaining[os.write(self.active, remaining) :]
            self.size += len(line)
        except BaseException:
            self._close_active()
            raise
        finally:
            fcntl.flock(self.snapshot_lock, fcntl.LOCK_UN)


def _snapshot_generations(directory: int, resources: ExitStack):
    snapshot = []
    lock = open_history_file(directory, "snapshot.lock", 0o400)
    with os.fdopen(lock, "rb"):
        fcntl.flock(lock, fcntl.LOCK_SH)
        for generation in reversed(range(HISTORY_FILE_COUNT)):
            try:
                descriptor = open_history_file(
                    directory, _history_name(generation), 0o400
                )
            except FileNotFoundError:
                continue
            history = resources.enter_context(os.fdopen(descriptor, "rb"))
            size = min(os.fstat(descriptor).st_size, HISTORY_FILE_BYTES)
            snapshot.append((history, size))
    return snapshot


def _parse_record(line: bytes, cutoff_ns: int):
    try:
        record = json.loads(line)
    except (ValueError, RecursionError):
        return None
    timestamp = record.get("time_ns") if isinstance(record, dict) else None
    if type(timestamp) is int and timestamp >= cutoff_ns:
        return record
    return None


def _read_generation(history, remaining: int, cutoff_ns: int):
    while remaining:
        line = history.readline(remaining)
        remaining -= len(line)
        if not line.endswith(b"\n"):
            break
        record = _parse_record(line, cutoff_ns)
        if record is not None:
            yield record


def read_launch_history(directory: Path, cutoff_ns: int):
    with ExitStack() as resources:
        try:
            descriptor = open_history_directory(directory, create=False)
            resources.callback(os.close, descriptor)
            snapshot = _snapshot_generations(descriptor, resources)
        except FileNotFoundError:
            return
        for history, size in snapshot:
            yield from _read_generation(history, size, cutoff_ns)
