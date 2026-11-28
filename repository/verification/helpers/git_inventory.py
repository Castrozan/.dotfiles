import os
import subprocess
from pathlib import Path

GIT_TIMEOUT_SECONDS = 10
PUBLIC_PATHS = ("--", ".", ":(exclude)private-configuration")


def _git_file_listing(repository: Path, *arguments: str) -> bytes:
    return subprocess.run(
        ["git", "ls-files", "-z", *arguments],
        cwd=repository,
        check=True,
        capture_output=True,
        timeout=GIT_TIMEOUT_SECONDS,
    ).stdout


def _listed_paths(listing: bytes) -> list[str]:
    return [os.fsdecode(path) for path in listing.split(b"\0") if path]


def tracked_public_paths(repository: Path) -> list[str]:
    return _listed_paths(
        _git_file_listing(repository, "--recurse-submodules", *PUBLIC_PATHS)
    )


def agent_harness_checkout(repository: Path) -> Path | None:
    agent_harness = repository / "agent-harness"
    if not (agent_harness / ".git").exists():
        return None
    index_entry = _git_file_listing(repository, "--stage", "--", "agent-harness")
    return agent_harness if index_entry.startswith(b"160000 ") else None


def untracked_public_paths(repository: Path) -> list[str]:
    options = ("--others", "--exclude-standard")
    paths = _listed_paths(_git_file_listing(repository, *options, *PUBLIC_PATHS))
    if checkout := agent_harness_checkout(repository):
        paths.extend(
            f"{checkout.name}/{path}"
            for path in _listed_paths(_git_file_listing(checkout, *options))
        )
    return paths
