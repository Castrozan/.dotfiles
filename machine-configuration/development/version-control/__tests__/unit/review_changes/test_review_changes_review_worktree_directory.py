import subprocess
from pathlib import Path

import pytest

import review_worktree_directory


def git(repository: Path, *arguments: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "user.email=test@example.com",
            "-c",
            "user.name=test",
            *arguments,
        ],
        cwd=repository,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    repository = (tmp_path / "repository").resolve()
    repository.mkdir()
    git(repository, "init", "--quiet")
    git(repository, "commit", "--quiet", "--allow-empty", "--message", "chore: init")
    return repository


def test_review_worktree_directory_sits_under_the_repository_worktrees(
    repository, monkeypatch
):
    monkeypatch.chdir(repository)
    created = review_worktree_directory.create_review_worktree_directory("review-")
    assert created.is_dir()
    assert created.parent == repository / ".worktrees"
    assert created.name.startswith("review-")


def test_review_started_in_a_linked_worktree_still_lands_in_the_main_repository(
    repository, monkeypatch
):
    linked_worktree = repository / ".worktrees" / "linked"
    git(repository, "worktree", "add", "--quiet", "--detach", str(linked_worktree))
    monkeypatch.chdir(linked_worktree)
    created = review_worktree_directory.create_review_worktree_directory("review-")
    assert created.parent == repository / ".worktrees"
