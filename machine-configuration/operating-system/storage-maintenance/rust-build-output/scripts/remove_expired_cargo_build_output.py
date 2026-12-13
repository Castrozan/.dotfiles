#!/usr/bin/env python3
import argparse
import os
import shutil
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

CACHE_DIRECTORY_TAG_NAME = "CACHEDIR.TAG"
CARGO_CACHE_DIRECTORY_TAG_MARKER = "cache directory tag created by cargo"
SECONDS_PER_DAY = 86400
BYTES_PER_GIGABYTE = 1024**3
BYTES_PER_ALLOCATED_BLOCK = 512


@dataclass(frozen=True)
class RetentionPolicy:
    longest_unused_seconds: float
    largest_size_bytes: int


@dataclass(frozen=True)
class BuildOutputUsage:
    size_bytes: int
    last_used_timestamp: float


def is_cargo_cache_directory(directory: Path) -> bool:
    try:
        tag_text = (directory / CACHE_DIRECTORY_TAG_NAME).read_text(errors="replace")
    except OSError:
        return False
    return CARGO_CACHE_DIRECTORY_TAG_MARKER in tag_text


def cargo_home_directory() -> Path:
    return Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")).resolve()


def find_cargo_build_outputs(search_root: Path, cargo_home: Path) -> Iterator[Path]:
    search_root_device = search_root.stat().st_dev
    for current_directory, child_directory_names, file_names in os.walk(search_root):
        current_path = Path(current_directory)
        if current_path.resolve().is_relative_to(cargo_home):
            child_directory_names.clear()
            continue
        if CACHE_DIRECTORY_TAG_NAME in file_names and is_cargo_cache_directory(
            current_path
        ):
            child_directory_names.clear()
            yield current_path
            continue
        child_directory_names[:] = [
            name
            for name in child_directory_names
            if not name.startswith(".")
            and is_on_device(current_path / name, search_root_device)
        ]


def is_on_device(path: Path, device: int) -> bool:
    try:
        return path.lstat().st_dev == device
    except OSError:
        return False


def measure_build_output_usage(build_output: Path) -> BuildOutputUsage:
    size_bytes = 0
    last_used_timestamp = 0.0
    for current_directory, _, file_names in os.walk(build_output):
        for file_name in file_names:
            try:
                file_status = os.lstat(os.path.join(current_directory, file_name))
            except OSError:
                continue
            size_bytes += file_status.st_blocks * BYTES_PER_ALLOCATED_BLOCK
            last_used_timestamp = max(
                last_used_timestamp, file_status.st_atime, file_status.st_mtime
            )
    return BuildOutputUsage(size_bytes, last_used_timestamp)


def has_expired(
    usage: BuildOutputUsage, policy: RetentionPolicy, now_timestamp: float
) -> bool:
    if usage.size_bytes > policy.largest_size_bytes:
        return True
    return now_timestamp - usage.last_used_timestamp > policy.longest_unused_seconds


def remove_expired_build_outputs(
    search_roots: list[Path],
    policy: RetentionPolicy,
    now_timestamp: float,
    cargo_home: Path,
    dry_run: bool,
) -> list[Path]:
    expired_build_outputs = []
    for search_root in search_roots:
        if not search_root.is_dir():
            continue
        for build_output in find_cargo_build_outputs(search_root, cargo_home):
            usage = measure_build_output_usage(build_output)
            if not has_expired(usage, policy, now_timestamp):
                continue
            expired_build_outputs.append(build_output)
            print(
                f"{'would remove' if dry_run else 'removing'} {build_output} ({usage.size_bytes / BYTES_PER_GIGABYTE:.1f} GiB)"
            )
            if not dry_run:
                shutil.rmtree(build_output, ignore_errors=True)
    return expired_build_outputs


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Remove whole Cargo build output directories that went unused or outgrew a ceiling."
    )
    parser.add_argument("--unused-days", type=float, required=True)
    parser.add_argument("--largest-size-gigabytes", type=float, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("search_roots", nargs="+", type=Path)
    return parser.parse_args(arguments)


def main(arguments: list[str]) -> int:
    parsed = parse_arguments(arguments)
    policy = RetentionPolicy(
        longest_unused_seconds=parsed.unused_days * SECONDS_PER_DAY,
        largest_size_bytes=int(parsed.largest_size_gigabytes * BYTES_PER_GIGABYTE),
    )
    remove_expired_build_outputs(
        parsed.search_roots, policy, time.time(), cargo_home_directory(), parsed.dry_run
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
