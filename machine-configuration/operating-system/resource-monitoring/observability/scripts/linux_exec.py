import re
import time
from collections import defaultdict
from collections.abc import Iterator
from typing import BinaryIO

SYSCALL_PREFIX = re.compile(rb"(?:node=[^\s]+\s+)?type=SYSCALL(?:\s+|$)")
AUDIT_TIMESTAMP = re.compile(rb"audit\(([0-9]+)\.([0-9]{1,9}):[0-9]+\):")
FIELD = re.compile(rb'(?:^|\s)([a-zA-Z0-9_]+)=("[^"]*"(?=\s|$)|[^\s]*)')
HEX_STRING = re.compile(rb"(?:[0-9a-fA-F]{2})+")
RETAINED_FIELDS = {b"msg", b"success", b"pid", b"ppid", b"uid", b"exe", b"comm", b"key"}
RULE_KEY = b"dotfiles-exec"


def audit_bytes(value: bytes) -> bytes:
    if value.startswith(b'"') and value.endswith(b'"') and len(value) >= 2:
        return value[1:-1]
    if HEX_STRING.fullmatch(value):
        return bytes.fromhex(value.decode("ascii"))
    raise ValueError


def rule_key_matches(value: bytes) -> bool:
    if value == RULE_KEY:
        return True
    try:
        return RULE_KEY in audit_bytes(value).split(b"\x01")
    except ValueError:
        return False


def audit_integer(value: bytes) -> int:
    if not value.isdigit():
        raise ValueError
    return int(value)


def audit_time_ns(value: bytes) -> int:
    timestamp = AUDIT_TIMESTAMP.fullmatch(value)
    if timestamp is None:
        raise ValueError
    seconds, fraction = timestamp.groups()
    return int(seconds) * 1_000_000_000 + int(fraction.ljust(9, b"0"))


def audit_string(value: bytes) -> str:
    decoded = audit_bytes(value)
    if b"\x00" in decoded:
        raise ValueError
    return decoded.decode("utf-8", "surrogateescape")


def executable_path(value: bytes) -> str:
    path = audit_string(value)
    if path in {"", "<no_memory>", "<too_long>"}:
        raise ValueError
    return path


def execution_record(fields: dict[bytes, bytes], time_ns: int) -> dict[str, object]:
    pid = audit_integer(fields[b"pid"])
    if pid == 0:
        raise ValueError
    record = {
        "record": "exec",
        "time_ns": time_ns,
        "pid": pid,
        "parent_pid": audit_integer(fields[b"ppid"]),
        "uid": audit_integer(fields[b"uid"]),
        "executable": executable_path(fields[b"exe"]),
    }
    name = audit_string(fields.get(b"comm", b'""'))
    if name:
        record["name"] = name
    return record


def retained_fields(record: bytes) -> dict[bytes, list[bytes]]:
    fields = defaultdict(list)
    for field in FIELD.finditer(record):
        name, value = field.groups()
        if name in RETAINED_FIELDS:
            fields[name].append(value)
    return fields


def execution_or_gap(
    fields: dict[bytes, bytes], repeated_fields: bool
) -> dict[str, object]:
    timestamp = None
    try:
        timestamp = audit_time_ns(fields[b"msg"])
        if fields.get(b"success") != b"yes" or repeated_fields:
            raise ValueError
        return execution_record(fields, timestamp)
    except (KeyError, ValueError):
        return {
            "record": "gap",
            "time_ns": time.time_ns() if timestamp is None else timestamp,
            "reason": "linux-audit-malformed",
        }


def keyed_fields(
    record: bytes,
) -> tuple[dict[bytes, bytes], bool] | None:
    grouped_fields = retained_fields(record)
    if not any(map(rule_key_matches, grouped_fields.get(b"key", []))):
        return None
    fields = {name: values[-1] for name, values in grouped_fields.items()}
    return fields, any(len(values) > 1 for values in grouped_fields.values())


def keyed_execution(record: bytes) -> dict[str, object] | None:
    parsed_fields = keyed_fields(record)
    if parsed_fields is None:
        return None
    fields, repeated_fields = parsed_fields
    if fields.get(b"success") == b"no" and not repeated_fields:
        return None
    return execution_or_gap(fields, repeated_fields)


def linux_launches(stream: BinaryIO) -> Iterator[dict[str, object]]:
    for line in stream:
        raw_record = line.partition(b"\x1d")[0]
        header = SYSCALL_PREFIX.match(raw_record)
        if header is None:
            continue
        record = keyed_execution(raw_record[header.end() :])
        if record is not None:
            yield record
