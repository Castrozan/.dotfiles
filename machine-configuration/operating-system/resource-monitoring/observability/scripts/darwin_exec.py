import json
import re
import time
from calendar import timegm
from collections.abc import Iterator
from datetime import datetime
from typing import BinaryIO

MAX_EVENT_BYTES = 1024 * 1024
DISCARD_BYTES = 64 * 1024
WALL_TIME = re.compile(
    r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{1,9}))?Z"
)


def wall_time_ns(value: object) -> int:
    if isinstance(value, str) and (match := WALL_TIME.fullmatch(value)):
        try:
            seconds = timegm(datetime.fromisoformat(match[1]).timetuple())
            return seconds * 1_000_000_000 + int((match[2] or "").ljust(9, "0"))
        except (ValueError, OverflowError):
            pass
    return time.time_ns()


def unsigned_integer(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def exact_executable_path(executable: dict) -> str | None:
    path = executable["path"]
    if executable.get("path_truncated") or not isinstance(path, str):
        return None
    if path.startswith("/") and "\x00" not in path:
        return path
    return None


def target_parent_pid(target: dict) -> int | None:
    parent_pid = unsigned_integer(target.get("ppid"))
    parent_token = target.get("parent_audit_token")
    if parent_pid is None and isinstance(parent_token, dict):
        return unsigned_integer(parent_token.get("pid"))
    return parent_pid


def launch_record(event: dict, timestamp: int) -> dict | None:
    try:
        target = event["event"]["exec"]["target"]
        path = exact_executable_path(target["executable"])
        audit_token = target["audit_token"]
        pid = unsigned_integer(audit_token["pid"])
    except (KeyError, TypeError):
        return None
    if path is None or not pid:
        return None
    return {
        "record": "exec",
        "time_ns": timestamp,
        "pid": pid,
        "parent_pid": target_parent_pid(target),
        "uid": unsigned_integer(audit_token.get("ruid")),
        "executable": path,
    }


def event_lines(stream: BinaryIO) -> Iterator[bytes | None]:
    for line in iter(lambda: stream.readline(MAX_EVENT_BYTES + 1), b""):
        if len(line) <= MAX_EVENT_BYTES:
            yield line
            continue
        while line and not line.endswith(b"\n"):
            line = stream.readline(DISCARD_BYTES)
        yield None


def decode_event(line: bytes) -> dict | None:
    try:
        event = json.loads(line)
    except (ValueError, RecursionError):
        return None
    return event if isinstance(event, dict) else None


def sequence_loss(
    event: dict, line_number: int, previous_sequences: dict[str, tuple[int, int]]
) -> int:
    lost = 0
    for field in ("global_seq_num", "seq_num"):
        sequence = unsigned_integer(event.get(field))
        if sequence is None:
            continue
        if field in previous_sequences:
            previous, previous_line = previous_sequences[field]
            lost = max(lost, sequence - previous - (line_number - previous_line))
        previous_sequences[field] = (sequence, line_number)
    return lost


def gap_record(reason: str, timestamp: int) -> dict:
    return {"record": "gap", "time_ns": timestamp, "reason": reason}


def records_from_event(
    event: dict, line_number: int, previous_sequences: dict[str, tuple[int, int]]
) -> Iterator[dict]:
    timestamp = wall_time_ns(event.get("time"))
    lost = sequence_loss(event, line_number, previous_sequences)
    if lost:
        yield {**gap_record("sequence_gap", timestamp), "lost": lost}

    record = launch_record(event, timestamp)
    yield (record if record is not None else gap_record("malformed_record", timestamp))


def darwin_launches(stream: BinaryIO) -> Iterator[dict]:
    previous_sequences: dict[str, tuple[int, int]] = {}
    for line_number, line in enumerate(event_lines(stream)):
        if line is None:
            yield gap_record("oversized_record", time.time_ns())
            continue
        event = decode_event(line)
        if event is None:
            yield gap_record("malformed_record", time.time_ns())
            continue

        yield from records_from_event(event, line_number, previous_sequences)
