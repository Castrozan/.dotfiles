#!/usr/bin/env python3
import argparse
import fcntl
import os
import shutil
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import IO

CACHE_DIRECTORY_TAG_NAME = "CACHEDIR.TAG"
CARGO_CACHE_DIRECTORY_TAG_MARKER = "cache directory tag created by cargo"
SECONDS_PER_DAY = 86400
BYTES_PER_GIGABYTE = 1024**3
BYTES_PER_ALLOCATED_BLOCK = 512
CARGO_BUILD_LOCK_PATTERNS = (".cargo-lock", "*/.cargo-lock", "*/*/.cargo-lock")
SECONDS_BETWEEN_LOCK_ATTEMPTS = 5


@dataclass(frozen=True)
class RetentionPolicy:
    longest_unused_seconds: float
    largest_size_bytes: int
    longest_wait_for_running_build_seconds: float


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
        if is_cargo_build_output(current_path, file_names, cargo_home):
            yield current_path
        child_directory_names[:] = searchable_child_directory_names(
            current_path,
            child_directory_names,
            file_names,
            cargo_home,
            search_root_device,
        )


def is_cargo_build_output(
    directory: Path, file_names: list[str], cargo_home: Path
) -> bool:
    if directory.resolve().is_relative_to(cargo_home):
        return False
    return CACHE_DIRECTORY_TAG_NAME in file_names and is_cargo_cache_directory(
        directory
    )


def searchable_child_directory_names(
    directory: Path,
    child_directory_names: list[str],
    file_names: list[str],
    cargo_home: Path,
    search_root_device: int,
) -> list[str]:
    if directory.resolve().is_relative_to(cargo_home):
        return []
    if is_cargo_build_output(directory, file_names, cargo_home):
        return []
    return [
        name
        for name in child_directory_names
        if not name.startswith(".")
        and is_on_device(directory / name, search_root_device)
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


def find_expired_build_outputs(
    search_roots: list[Path],
    policy: RetentionPolicy,
    now_timestamp: float,
    cargo_home: Path,
) -> Iterator[tuple[Path, BuildOutputUsage]]:
    for search_root in filter(Path.is_dir, search_roots):
        for build_output in find_cargo_build_outputs(search_root, cargo_home):
            usage = measure_build_output_usage(build_output)
            if has_expired(usage, policy, now_timestamp):
                yield build_output, usage


def remove_expired_build_outputs(
    search_roots: list[Path],
    policy: RetentionPolicy,
    now_timestamp: float,
    cargo_home: Path,
    dry_run: bool,
) -> list[Path]:
    expired_build_outputs = []
    action = "would remove" if dry_run else "removing"
    for build_output, usage in find_expired_build_outputs(
        search_roots, policy, now_timestamp, cargo_home
    ):
        print(
            f"{action} {build_output} ({usage.size_bytes / BYTES_PER_GIGABYTE:.1f} GiB)"
        )
        if dry_run or remove_once_no_build_runs(
            build_output, policy.longest_wait_for_running_build_seconds
        ):
            expired_build_outputs.append(build_output)
    return expired_build_outputs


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


def home_search_roots(home_directory: Path, skipped_names: list[str]) -> list[Path]:
    return [
        child
        for child in sorted(home_directory.iterdir())
        if child.is_dir()
        and not child.name.startswith(".")
        and child.name not in skipped_names
    ]


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Remove whole Cargo build output directories that went unused or outgrew a ceiling."
    )
    parser.add_argument("--unused-days", type=float, required=True)
    parser.add_argument("--largest-size-gigabytes", type=float, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--longest-wait-for-running-build-seconds", type=float, default=3600
    )
    parser.add_argument("--home-directory", type=Path, required=True)
    parser.add_argument("--skipped-home-directory-name", action="append", default=[])
    return parser.parse_args(arguments)


def main(arguments: list[str]) -> int:
    parsed = parse_arguments(arguments)
    policy = RetentionPolicy(
        longest_unused_seconds=parsed.unused_days * SECONDS_PER_DAY,
        largest_size_bytes=int(parsed.largest_size_gigabytes * BYTES_PER_GIGABYTE),
        longest_wait_for_running_build_seconds=parsed.longest_wait_for_running_build_seconds,
    )
    remove_expired_build_outputs(
        home_search_roots(parsed.home_directory, parsed.skipped_home_directory_name),
        policy,
        time.time(),
        cargo_home_directory(),
        parsed.dry_run,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
