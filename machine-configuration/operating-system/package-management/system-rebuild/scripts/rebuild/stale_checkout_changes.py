import subprocess
import sys
import time
from pathlib import Path

INTERRUPTED_OPERATION_MARKERS = (
    "rebase-merge",
    "rebase-apply",
    "MERGE_HEAD",
    "CHERRY_PICK_HEAD",
    "REVERT_HEAD",
)
GIT_TIMEOUT_SECONDS = 120


def git(repository, *arguments):
    return subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=True,
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
    ).stdout


def nested_repositories(checkout):
    listed = git(
        checkout,
        "submodule",
        "--quiet",
        "foreach",
        "--recursive",
        "echo $displaypath",
    )
    return [checkout / path for path in listed.splitlines()]


def has_interrupted_operation(repository):
    marker_arguments = [
        argument
        for marker in INTERRUPTED_OPERATION_MARKERS
        for argument in ("--git-path", marker)
    ]
    marker_paths = git(
        repository, "rev-parse", "--path-format=absolute", *marker_arguments
    )
    return any(Path(path).exists() for path in marker_paths.splitlines())


def uncommitted_tracked_paths(repository):
    status = git(
        repository,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=no",
        "--ignore-submodules=all",
    )
    entries = iter(status.split("\0"))
    paths = []
    for entry in entries:
        if not entry:
            continue
        paths.append(entry[3:])
        if entry[0] in "RC":
            paths.append(next(entries))
    return paths


def last_change_time(path):
    while not (path.exists() or path.is_symlink()):
        path = path.parent
    return path.lstat().st_mtime


def stash_when_stale(repository, stale_seconds):
    paths = uncommitted_tracked_paths(repository)
    if not paths or has_interrupted_operation(repository):
        return
    idle_seconds = int(
        time.time() - max(last_change_time(repository / path) for path in paths)
    )
    if idle_seconds < stale_seconds:
        return
    git(
        repository,
        "stash",
        "push",
        "--message",
        f"rebuild set aside uncommitted work idle for {idle_seconds} seconds",
    )
    print(
        f":: Stashed uncommitted work idle for {idle_seconds} seconds in {repository};"
        f" find it with: git -C {repository} stash list",
        file=sys.stderr,
    )


def main():
    checkout = Path(sys.argv[1])
    stale_seconds = int(sys.argv[2])
    try:
        for repository in [*reversed(nested_repositories(checkout)), checkout]:
            stash_when_stale(repository, stale_seconds)
    except subprocess.CalledProcessError as error:
        print(error.stderr.strip(), file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
