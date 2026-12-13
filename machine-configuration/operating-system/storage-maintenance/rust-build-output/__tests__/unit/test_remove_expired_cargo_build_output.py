import os
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from remove_expired_cargo_build_output import (
    CACHE_DIRECTORY_TAG_NAME,
    BuildOutputUsage,
    RetentionPolicy,
    has_expired,
    remove_expired_build_outputs,
)

CARGO_TAG_TEXT = "Signature: 8a477f597d28d172789f06886806bc55\n# This file is a cache directory tag created by cargo.\n"
FOREIGN_TAG_TEXT = "Signature: 8a477f597d28d172789f06886806bc55\n# This file is a cache directory tag created by restic.\n"
NOW_TIMESTAMP = 2_000_000_000.0
POLICY_EXPIRING_EVERYTHING = RetentionPolicy(
    longest_unused_seconds=0, largest_size_bytes=0
)


def create_tagged_directory(directory: Path, tag_text: str) -> Path:
    directory.mkdir(parents=True)
    (directory / CACHE_DIRECTORY_TAG_NAME).write_text(tag_text)
    (directory / "artifact.rlib").write_bytes(b"compiled")
    return directory


@given(
    size_bytes=st.integers(min_value=0, max_value=10**13),
    unused_seconds=st.floats(min_value=0, max_value=10**9),
    largest_size_bytes=st.integers(min_value=0, max_value=10**13),
    longest_unused_seconds=st.floats(min_value=0, max_value=10**9),
)
def test_build_output_expires_exactly_when_unused_too_long_or_too_large(
    size_bytes, unused_seconds, largest_size_bytes, longest_unused_seconds
):
    usage = BuildOutputUsage(size_bytes, NOW_TIMESTAMP - unused_seconds)
    policy = RetentionPolicy(longest_unused_seconds, largest_size_bytes)

    expired = has_expired(usage, policy, NOW_TIMESTAMP)

    measured_unused_seconds = NOW_TIMESTAMP - usage.last_used_timestamp
    assert expired == (
        size_bytes > largest_size_bytes
        or measured_unused_seconds > longest_unused_seconds
    )


def test_removal_reaches_only_cargo_build_output_outside_cargo_home_and_hidden_directories(
    tmp_path,
):
    search_root = tmp_path / "home"
    expired_build_output = create_tagged_directory(
        search_root / "repo" / "project" / "target", CARGO_TAG_TEXT
    )
    cargo_home = search_root / "cargo-home"
    survivors = [
        create_tagged_directory(cargo_home / "registry", CARGO_TAG_TEXT),
        create_tagged_directory(
            search_root / "repo" / ".hidden" / "target", CARGO_TAG_TEXT
        ),
        create_tagged_directory(search_root / "backups" / "cache", FOREIGN_TAG_TEXT),
    ]
    untagged_directory = search_root / "repo" / "project" / "source"
    untagged_directory.mkdir()

    removed = remove_expired_build_outputs(
        [search_root],
        POLICY_EXPIRING_EVERYTHING,
        NOW_TIMESTAMP,
        cargo_home.resolve(),
        dry_run=False,
    )

    assert removed == [expired_build_output]
    assert not expired_build_output.exists()
    assert all(os.path.isdir(survivor) for survivor in [*survivors, untagged_directory])
