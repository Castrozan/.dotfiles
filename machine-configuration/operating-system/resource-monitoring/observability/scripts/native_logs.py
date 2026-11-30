import json
import os
import re
import selectors
import subprocess
import sys
import time
from collections import deque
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


def _darwin_command(source, minutes):
    predicate = (
        f'process == "{source}" OR subsystem == "{source}"'
        if source
        else "messageType == error OR messageType == fault"
    )
    action = (
        ["stream", "--type=log"]
        if minutes is None
        else ["show", "--last", f"{minutes}m", "--no-pager"]
    )
    return ["/usr/bin/log", *action, "--style=ndjson", "--predicate", predicate]


def _journal_command(source, minutes, limit):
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


def _native_command(source, minutes, limit):
    if source is not None and not SOURCE.fullmatch(source):
        raise ValueError("Expected a literal unit, process, or subsystem name")
    if sys.platform == "darwin":
        return _darwin_command(source, minutes)
    if sys.platform.startswith("linux"):
        return _journal_command(source, minutes, limit)
    raise RuntimeError("Native logs are unavailable on this platform")


def _first_text(record: dict, keys: tuple[str, ...]) -> str:
    for key in keys:
        value = record.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def _darwin_record(record):
    timestamp = record.get("timestamp")
    message = record.get("eventMessage")
    if not isinstance(timestamp, str) or not isinstance(message, str):
        return None
    process_path = _first_text(record, ("processImagePath",))
    service = _first_text(record, ("subsystem",)) or os.path.basename(process_path)
    return {
        "timestamp": timestamp[:128],
        "service": service[:255] or "unknown",
        "message": message[:MAX_MESSAGE_LENGTH],
    }


def _journal_record(record):
    try:
        offset = timedelta(microseconds=int(record["__REALTIME_TIMESTAMP"]))
        timestamp = (datetime(1970, 1, 1, tzinfo=UTC) + offset).isoformat()
    except (KeyError, ValueError, TypeError, OverflowError):
        return None
    message = record.get("MESSAGE")
    return {
        **_journal_details(record),
        "timestamp": timestamp,
        "service": _first_text(record, JOURNAL_SERVICES)[:255] or "unknown",
        "message": message[:MAX_MESSAGE_LENGTH] if isinstance(message, str) else "",
    }


def _journal_details(record):
    details = {
        output: int(record[field])
        for field, output in JOURNAL_METRICS.items()
        if re.fullmatch(r"[0-9]{1,20}", _first_text(record, (field,)))
    }
    if invocation := _first_text(record, JOURNAL_INVOCATIONS):
        details["invocation_id"] = invocation[:128]
    return details


def _record(line):
    convert = _darwin_record if sys.platform == "darwin" else _journal_record
    try:
        record = json.loads(line)
    except (ValueError, RecursionError):
        return None
    return convert(record) if isinstance(record, dict) else None


def _read_chunks(stream, deadline):
    with selectors.DefaultSelector() as selector:
        selector.register(stream, selectors.EVENT_READ)
        while True:
            timeout = None if deadline is None else max(0, deadline - time.monotonic())
            if not selector.select(timeout):
                raise RuntimeError("Native log query timed out")
            chunk = os.read(stream.fileno(), MAX_LINE_BYTES)
            if not chunk:
                return
            yield chunk


def _lines(chunks):
    trailing = b""
    for chunk in chunks:
        parts = chunk.split(b"\n")
        parts[0] = trailing + parts[0]
        for line in parts[:-1]:
            if len(line) <= MAX_LINE_BYTES:
                yield line
        trailing = parts[-1][: MAX_LINE_BYTES + 1]
    if 0 < len(trailing) <= MAX_LINE_BYTES:
        yield trailing


def _wait_for_exit(process, deadline):
    grace = None if deadline is None else max(0, deadline - time.monotonic())
    try:
        status = process.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Native log query timed out") from None
    if status:
        raise RuntimeError(f"Native log access failed (exit {status})")


def _native_records(command, timeout):
    deadline = None if timeout is None else time.monotonic() + timeout
    with subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as process:
        try:
            for line in _lines(_read_chunks(process.stdout, deadline)):
                record = _record(line)
                if record is not None:
                    yield record
            _wait_for_exit(process, deadline)
        finally:
            if process.poll() is None:
                process.kill()


def read_native_logs(source, minutes, limit):
    if not 1 <= minutes <= MAX_MINUTES or not 1 <= limit <= MAX_RECORDS:
        raise ValueError("Native log query is outside supported bounds")
    command = _native_command(source, minutes, limit)
    return list(deque(_native_records(command, QUERY_TIMEOUT_SECONDS), maxlen=limit))


def follow_native_logs(source):
    return _native_records(_native_command(source, None, 0), None)
