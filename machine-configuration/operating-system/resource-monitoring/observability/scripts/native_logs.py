import json
import os
import re
import selectors
import subprocess
import sys
import time
from collections import deque
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

MAX_MINUTES = 1440
MAX_RECORDS = 1000
QUERY_TIMEOUT_SECONDS = 10
MAX_LINE_BYTES = 64 * 1024
MAX_MESSAGE_LENGTH = 4096
SOURCE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.@-]{0,254}")
JOURNAL_SERVICES = (
    "USER_UNIT",
    "UNIT",
    "OBJECT_SYSTEMD_USER_UNIT",
    "OBJECT_SYSTEMD_UNIT",
    "_SYSTEMD_USER_UNIT",
    "_SYSTEMD_UNIT",
    "SYSLOG_IDENTIFIER",
)
JOURNAL_INVOCATIONS = (
    "USER_INVOCATION_ID",
    "INVOCATION_ID",
    "OBJECT_SYSTEMD_INVOCATION_ID",
    "_SYSTEMD_INVOCATION_ID",
)
JOURNAL_METRICS = {
    "CPU_USAGE_NSEC": "cpu_usage_nsec",
    "MEMORY_PEAK": "memory_peak_bytes",
}


def _native_command(source: str | None, minutes: int | None, limit: int) -> list[str]:
    if source is not None and not SOURCE.fullmatch(source):
        raise ValueError("Expected a literal unit, process, or subsystem name")

    if sys.platform == "darwin":
        predicate = "messageType == error OR messageType == fault"
        if source is not None:
            predicate = f'process == "{source}" OR subsystem == "{source}"'
        action = (
            ["stream", "--type=log"]
            if minutes is None
            else ["show", "--last", f"{minutes}m", "--no-pager"]
        )
        return [
            "/usr/bin/log",
            *action,
            "--style=ndjson",
            "--predicate",
            predicate,
        ]

    if not sys.platform.startswith("linux"):
        raise RuntimeError("Native logs are unavailable on this platform")

    fields = ("MESSAGE", *JOURNAL_SERVICES, *JOURNAL_INVOCATIONS, *JOURNAL_METRICS)
    command = [
        "journalctl",
        "--no-pager",
        "--output=json",
        "--output-fields=" + ",".join(fields),
    ]
    if minutes is None:
        command.extend(("--follow", "--lines=0"))
    else:
        command.extend(("--since", f"{minutes} minutes ago", f"--lines={limit}"))
    if source is not None:
        command.extend(("--unit", source, "--user-unit", source))
    return command


def _first_text(record: dict, keys: tuple[str, ...]) -> str:
    for key in keys:
        value = record.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def _record(line: bytes) -> dict | None:
    try:
        record = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if not isinstance(record, dict):
        return None

    if sys.platform == "darwin":
        timestamp = record.get("timestamp")
        message = record.get("eventMessage")
        process_path = _first_text(record, ("processImagePath",))
        service = _first_text(record, ("subsystem",)) or os.path.basename(process_path)
        if not isinstance(timestamp, str) or not isinstance(message, str):
            return None
        return {
            "timestamp": timestamp[:128],
            "service": service[:255] or "unknown",
            "message": message[:MAX_MESSAGE_LENGTH],
        }

    try:
        offset = timedelta(microseconds=int(record["__REALTIME_TIMESTAMP"]))
        timestamp = (datetime(1970, 1, 1, tzinfo=UTC) + offset).isoformat()
    except (KeyError, ValueError, TypeError, OverflowError):
        return None
    message = record.get("MESSAGE")
    result = {
        "timestamp": timestamp,
        "service": _first_text(record, JOURNAL_SERVICES)[:255] or "unknown",
        "message": message[:MAX_MESSAGE_LENGTH] if isinstance(message, str) else "",
    }
    invocation = _first_text(record, JOURNAL_INVOCATIONS)
    if invocation:
        result["invocation_id"] = invocation[:128]
    for journal_field, result_field in JOURNAL_METRICS.items():
        value = record.get(journal_field)
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,20}", value):
            result[result_field] = int(value)
    return result


def _lines(stream, deadline: float | None) -> Iterator[bytes]:
    partial = b""
    oversized = False
    with selectors.DefaultSelector() as selector:
        selector.register(stream, selectors.EVENT_READ)
        while True:
            remaining = None if deadline is None else deadline - time.monotonic()
            if (
                remaining is not None
                and remaining <= 0
                or not selector.select(remaining)
            ):
                raise RuntimeError("Native log query timed out")
            chunk = os.read(stream.fileno(), MAX_LINE_BYTES)
            if not chunk:
                if partial:
                    yield partial
                return
            fragments = chunk.split(b"\n")
            for fragment in fragments[:-1]:
                if not oversized and len(partial) + len(fragment) <= MAX_LINE_BYTES:
                    yield partial + fragment
                partial = b""
                oversized = False
            if not oversized:
                tail = fragments[-1]
                oversized = len(partial) + len(tail) > MAX_LINE_BYTES
                partial = b"" if oversized else partial + tail


def _native_records(command: list[str], timeout: int | None) -> Iterator[dict]:
    deadline = None if timeout is None else time.monotonic() + timeout
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
    except OSError as error:
        raise RuntimeError(f"Native log reader: {error.strerror}") from None

    with process:
        try:
            for line in _lines(process.stdout, deadline):
                record = _record(line)
                if record is not None:
                    yield record
            grace = None if deadline is None else max(0, deadline - time.monotonic())
            status = process.wait(timeout=grace)
            if status:
                raise RuntimeError(f"Native log access failed (exit {status})")
        except subprocess.TimeoutExpired:
            raise RuntimeError("Native log query timed out") from None
        except OSError as error:
            raise RuntimeError(f"Cannot read native logs: {error.strerror}") from None
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()


def read_native_logs(source: str | None, minutes: int, limit: int) -> list[dict]:
    if not 1 <= minutes <= MAX_MINUTES or not 1 <= limit <= MAX_RECORDS:
        raise ValueError("Native log query is outside supported bounds")
    command = _native_command(source, minutes, limit)
    return list(deque(_native_records(command, QUERY_TIMEOUT_SECONDS), maxlen=limit))


def follow_native_logs(source: str | None) -> Iterator[dict]:
    return _native_records(_native_command(source, None, 0), None)
