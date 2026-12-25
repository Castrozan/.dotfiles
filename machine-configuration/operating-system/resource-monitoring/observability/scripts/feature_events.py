import fcntl
import json
import os
import re
import stat
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import BinaryIO

MAX_FILE_BYTES = 1024 * 1024
FEATURE_NAME = re.compile(r"[A-Za-z0-9._-]{1,128}")
TRACE_ID = re.compile(r"[0-9a-f]{32}")
TRACEPARENT = re.compile(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}")


def validate_feature_name(value: str) -> str:
    if not FEATURE_NAME.fullmatch(value):
        raise ValueError("invalid feature name")
    return value


def _trace_id() -> str:
    traceparent = TRACEPARENT.fullmatch(os.environ.get("TRACEPARENT", ""))
    if traceparent and all(int(identifier, 16) for identifier in traceparent.groups()):
        return traceparent[1]
    return uuid.uuid4().hex


def _event_path() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME")
    state_path = Path(state_home) if state_home else Path.home() / ".local/state"
    return state_path / "dotfiles" / "observability" / "features.jsonl"


def _owned_regular_file(metadata):
    return stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.geteuid()


@contextmanager
def _open_private(path: Path, mode: str) -> Iterator[BinaryIO]:
    writable = mode == "ab"
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND if writable else os.O_RDONLY
    descriptor = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        metadata = os.fstat(descriptor)
        if not _owned_regular_file(metadata):
            raise OSError("invalid feature event file")
        if writable and stat.S_IMODE(metadata.st_mode) != 0o600:
            os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, mode, closefd=False) as stream:
            yield stream
    finally:
        os.close(descriptor)


@contextmanager
def _locked(path: Path, *, write: bool) -> Iterator[None]:
    if write:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with _open_private(path.with_suffix(".lock"), "ab") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        yield


def _record(event: dict) -> None:
    path = _event_path()
    line = (json.dumps(event, separators=(",", ":")) + "\n").encode()
    with _locked(path, write=True):
        with _open_private(path, "ab") as active:
            if os.fstat(active.fileno()).st_size + len(line) <= MAX_FILE_BYTES:
                active.write(line)
                return
        path.replace(path.with_suffix(".jsonl.1"))
        with _open_private(path, "ab") as active:
            active.write(line)


def _exit_status(error):
    if error.code is None:
        return 0
    return error.code if isinstance(error.code, int) else 1


def _record_elapsed(feature, started, status, trace_id):
    _record(
        {
            "timestamp": datetime.now(UTC).isoformat(),
            "feature": feature,
            "duration_ms": (time.monotonic_ns() - started) / 1_000_000,
            "status": int(status) if isinstance(status, int) else 1,
            "trace_id": trace_id or _trace_id(),
        }
    )


def observe(feature: str, run: Callable[[], int]) -> int:
    validate_feature_name(feature)
    started = time.monotonic_ns()
    status = 1
    trace_id = None
    with suppress(Exception):
        trace_id = _trace_id()
    try:
        status = run()
        return status
    except KeyboardInterrupt:
        status = 130
        raise
    except SystemExit as error:
        status = _exit_status(error)
        raise
    finally:
        with suppress(Exception):
            _record_elapsed(feature, started, status, trace_id)


def _valid_timing(duration, status):
    return (
        type(duration) in (int, float)
        and 0 <= duration < float("inf")
        and type(status) is int
    )


def _parse_event(line: bytes) -> tuple[datetime, dict]:
    event = json.loads(line)
    timestamp = datetime.fromisoformat(event["timestamp"])
    if timestamp.utcoffset() != timedelta(0):
        raise ValueError("feature timestamp is not UTC")
    feature = validate_feature_name(event["feature"])
    duration = event["duration_ms"]
    status = event["status"]
    trace_id = event["trace_id"]
    if not _valid_timing(duration, status):
        raise ValueError("invalid feature event")
    if not TRACE_ID.fullmatch(trace_id) or not int(trace_id, 16):
        raise ValueError("invalid trace ID")
    return timestamp, {
        "timestamp": event["timestamp"],
        "feature": feature,
        "duration_ms": duration,
        "status": status,
        "trace_id": trace_id,
    }


def _valid_events(stream: BinaryIO) -> Iterator[tuple[datetime, dict]]:
    for line in stream.read(MAX_FILE_BYTES).splitlines():
        with suppress(ValueError, TypeError, KeyError, OverflowError, RecursionError):
            yield _parse_event(line)


def read_feature_events(minutes: int) -> list[dict]:
    path = _event_path()
    now = datetime.now(UTC)
    cutoff = now - timedelta(minutes=minutes)
    events = []
    with suppress(OSError), _locked(path, write=False):
        for event_path in (path.with_suffix(".jsonl.1"), path):
            with suppress(OSError), _open_private(event_path, "rb") as stream:
                events += [
                    (timestamp, event)
                    for timestamp, event in _valid_events(stream)
                    if cutoff <= timestamp <= now
                ]
    return [event for _, event in sorted(events, key=lambda entry: entry[0])]
