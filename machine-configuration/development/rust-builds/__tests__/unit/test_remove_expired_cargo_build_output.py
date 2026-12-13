import fcntl
import os
from pathlib import Path

from remove_expired_cargo_build_output import (
    CACHE_DIRECTORY_TAG_NAME,
    RetentionPolicy,
    remove_expired_build_outputs,
)

CARGO_TAG_TEXT = "Signature: 8a477f597d28d172789f06886806bc55\n# This file is a cache directory tag created by cargo.\n"
FOREIGN_TAG_TEXT = "Signature: 8a477f597d28d172789f06886806bc55\n# This file is a cache directory tag created by restic.\n"
NOW_TIMESTAMP = 2_000_000_000.0
SECONDS_PER_DAY = 86400
POLICY = RetentionPolicy(
    longest_unused_seconds=5 * SECONDS_PER_DAY,
    largest_size_bytes=1024 * 1024,
    longest_wait_for_running_build_seconds=0,
)
SMALL_ARTIFACT = b"compiled"
OVERSIZED_ARTIFACT = os.urandom(4 * 1024 * 1024)


def create_tagged_directory(
    directory: Path, tag_text: str, unused_days: float, artifact: bytes = SMALL_ARTIFACT
) -> Path:
    directory.mkdir(parents=True)
    last_used_timestamp = NOW_TIMESTAMP - unused_days * SECONDS_PER_DAY
    for file_name, content in (
        (CACHE_DIRECTORY_TAG_NAME, tag_text.encode()),
        ("artifact.rlib", artifact),
    ):
        (directory / file_name).write_bytes(content)
        os.utime(directory / file_name, (last_used_timestamp, last_used_timestamp))
    return directory


def test_removes_exactly_the_idle_cargo_build_outputs_that_went_unused_or_outgrew_the_ceiling(
    tmp_path,
):
    search_root = tmp_path / "home"
    cargo_home = search_root / "cargo-home"
    expired = [
        create_tagged_directory(
            search_root / "repo" / "abandoned" / "target", CARGO_TAG_TEXT, unused_days=6
        ),
        create_tagged_directory(
            search_root / "repo" / "bloated" / "target",
            CARGO_TAG_TEXT,
            unused_days=0,
            artifact=OVERSIZED_ARTIFACT,
        ),
    ]
    survivors = [
        create_tagged_directory(
            search_root / "repo" / "active" / "target", CARGO_TAG_TEXT, unused_days=4
        ),
        create_tagged_directory(cargo_home / "registry", CARGO_TAG_TEXT, unused_days=6),
        create_tagged_directory(
            search_root / "repo" / ".hidden" / "target", CARGO_TAG_TEXT, unused_days=6
        ),
        create_tagged_directory(
            search_root / "backups" / "cache", FOREIGN_TAG_TEXT, unused_days=6
        ),
        create_tagged_directory(
            search_root / "repo" / "building" / "target", CARGO_TAG_TEXT, unused_days=6
        ),
    ]
    running_build_lock_path = survivors[-1] / "debug" / ".cargo-lock"
    running_build_lock_path.parent.mkdir()
    running_build_lock_path.touch()

    with running_build_lock_path.open() as running_build_lock:
        fcntl.flock(running_build_lock, fcntl.LOCK_EX)
        removed = remove_expired_build_outputs(
            [search_root], POLICY, NOW_TIMESTAMP, cargo_home.resolve(), dry_run=False
        )

    assert sorted(removed) == sorted(expired)
    assert not any(build_output.exists() for build_output in expired)
    assert all(survivor.is_dir() for survivor in survivors)
