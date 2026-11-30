import tempfile
from pathlib import Path

from review_command_runner import run_git

REPOSITORY_WORKTREES_DIRECTORY = ".worktrees"


def main_worktree_directory() -> Path:
    first_listed_worktree = run_git(["worktree", "list", "--porcelain"]).splitlines()[0]
    return Path(first_listed_worktree.removeprefix("worktree "))


def create_review_worktree_directory(prefix: str) -> Path:
    worktrees_directory = main_worktree_directory() / REPOSITORY_WORKTREES_DIRECTORY
    worktrees_directory.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=worktrees_directory))
