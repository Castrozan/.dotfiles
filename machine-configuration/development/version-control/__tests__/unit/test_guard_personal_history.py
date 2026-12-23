import os
import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[5]
GUARD_SCRIPT = REPOSITORY_ROOT / "repository/git-hooks/guard_personal_history.py"
POLICY_DIRECTORY = (
    REPOSITORY_ROOT / "agent-harness/hooks/runtime/pre-tool-use/prohibited-words-guard"
)
PERSONAL_EMAIL = "castro.lucas290@gmail.com"
PUBLIC_REMOTE = "https://github.com/Castrozan/tool.git"
PRIVATE_REMOTE = "git@github.com:Castrozan/secrets.git"
CLIENT_REMOTE = "git@gitlab.example.com:team/tool.git"


class GuardedRepository:
    def __init__(self, directory):
        self.directory = directory / "checkout"
        self.words_file = directory / "prohibited-words.txt"
        self.words_file.write_text("acme\n", encoding="utf-8")
        (directory / "private-repositories.txt").write_text("secrets\n")
        hooks = directory / "hooks"
        hooks.mkdir()
        self.environment = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith("GIT_")
        } | {
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "PROHIBITED_WORDS_FILE": str(self.words_file),
            "PYTHONPATH": str(POLICY_DIRECTORY),
        }
        hook = hooks / "commit-msg"
        hook.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{GUARD_SCRIPT}" commit-msg "$1"\n'
        )
        hook.chmod(0o755)
        self.git("init", "-q", "-b", "main", str(self.directory), cwd=directory)
        self.git("config", "user.name", "Castrozan")
        self.git("config", "user.email", PERSONAL_EMAIL)
        self.git("config", "core.hooksPath", str(hooks))

    def git(self, *arguments, cwd=None, check=True, **identity):
        return subprocess.run(
            ["git", *arguments],
            cwd=cwd or self.directory,
            env=self.environment | identity,
            capture_output=True,
            text=True,
            check=check,
        )

    def add_remote(self, url, name="origin"):
        self.git("remote", "add", name, url)

    def stage(self, content, path="notes.md"):
        (self.directory / path).write_text(content, encoding="utf-8")
        self.git("add", path)

    def commit(self, message="fix: change", *options, **identity):
        return self.git("commit", "-m", message, *options, check=False, **identity)

    def commit_unchecked(self, message="fix: change", **identity):
        self.git("commit", "--no-verify", "-m", message, **identity)

    def push(self, url, reference="refs/heads/main", source="HEAD"):
        local_object = self.git("rev-parse", source).stdout.strip()
        return subprocess.run(
            [sys.executable, str(GUARD_SCRIPT), "pre-push", "origin", url],
            cwd=self.directory,
            env=self.environment,
            input=f"{reference} {local_object} {reference} {'0' * 40}\n",
            capture_output=True,
            text=True,
            check=False,
        )


@pytest.fixture
def repository(tmp_path):
    return GuardedRepository(tmp_path)


FOREIGN_IDENTITIES = [
    {"GIT_AUTHOR_EMAIL": "someone@example.com"},
    {"GIT_COMMITTER_EMAIL": "someone@example.com"},
    {"GIT_AUTHOR_NAME": "Someone"},
]


@pytest.mark.parametrize("identity", FOREIGN_IDENTITIES)
@pytest.mark.parametrize("url", [PUBLIC_REMOTE, PRIVATE_REMOTE])
def test_foreign_identity_is_refused_at_commit_and_push(repository, identity, url):
    repository.add_remote(url)
    repository.stage("clean\n")
    assert repository.commit(**identity).returncode != 0
    repository.commit_unchecked(**identity)
    pushed = repository.push(url)
    assert pushed.returncode == 1
    assert "not Castrozan <" in pushed.stderr


def test_author_option_and_identity_trailers_are_refused(repository):
    repository.add_remote(PUBLIC_REMOTE)
    repository.stage("clean\n")
    assert repository.commit("fix: a", "--author=X <x@example.com>").returncode != 0
    trailer = "fix: a\n\nCo-authored-by: Someone <someone@example.com>"
    assert repository.commit(trailer).returncode != 0


@pytest.mark.parametrize(
    ("message", "path", "content"),
    [
        ("fix: Acme outage", "notes.md", "clean\n"),
        ("fix: change", "acme.md", "clean\n"),
        ("fix: change", "notes.md", "clean\nhosted at ACME\n"),
    ],
)
def test_client_name_is_refused_only_in_public_history(
    repository, message, path, content
):
    repository.add_remote(PUBLIC_REMOTE)
    repository.stage(content, path)
    assert repository.commit(message).returncode != 0
    repository.commit_unchecked(message)
    assert repository.push(PUBLIC_REMOTE).returncode == 1
    assert repository.push(PRIVATE_REMOTE).returncode == 0
    assert repository.push(CLIENT_REMOTE).returncode == 0


def test_clean_commit_passes_and_removing_a_client_name_is_allowed(repository):
    repository.stage("acme\nkept\n")
    repository.commit_unchecked()
    repository.git("update-ref", "refs/remotes/origin/main", "HEAD")
    repository.add_remote(PUBLIC_REMOTE)
    repository.stage("kept\n")
    assert repository.commit("fix: change", "-v").returncode == 0
    assert repository.push(PUBLIC_REMOTE).returncode == 0


def test_client_name_added_then_removed_before_the_push_is_refused(repository):
    repository.stage("acme\n")
    repository.commit_unchecked()
    repository.stage("clean\n")
    repository.commit_unchecked()
    assert repository.push(PUBLIC_REMOTE).returncode == 1


def test_upstream_authors_pass_but_client_history_does_not(repository):
    repository.add_remote(PUBLIC_REMOTE)
    repository.add_remote(CLIENT_REMOTE, "elsewhere")
    repository.stage("clean\n")
    repository.commit_unchecked(GIT_AUTHOR_EMAIL="someone@example.com")
    repository.git("update-ref", "refs/remotes/elsewhere/main", "HEAD")
    assert repository.push(PUBLIC_REMOTE).returncode == 0
    repository.stage("acme\n")
    repository.commit_unchecked()
    repository.git("update-ref", "refs/remotes/elsewhere/main", "HEAD")
    assert repository.push(PUBLIC_REMOTE).returncode == 1


def test_client_name_introduced_by_a_merge_resolution_is_refused(repository):
    repository.stage("base\n")
    repository.commit_unchecked()
    repository.git("checkout", "-qb", "side")
    repository.stage("side\n")
    repository.commit_unchecked()
    repository.git("checkout", "-q", "main")
    repository.stage("main\n")
    repository.commit_unchecked()
    repository.git("merge", "side", check=False)
    repository.stage("acme\n")
    repository.commit_unchecked("fix: merge")
    assert repository.push(PUBLIC_REMOTE).returncode == 1


def test_reference_names_and_annotated_tags_are_inspected(repository):
    repository.stage("clean\n")
    repository.commit_unchecked()
    assert repository.push(PUBLIC_REMOTE, "refs/heads/acme-fix").returncode == 1
    repository.git("tag", "-a", "v1", "-m", "release")
    assert repository.push(PUBLIC_REMOTE, "refs/tags/v1", "v1").returncode == 0
    repository.git("tag", "-a", "v2", "-m", "release for acme")
    assert repository.push(PUBLIC_REMOTE, "refs/tags/v2", "v2").returncode == 1


def test_missing_word_list_blocks_public_pushes(repository):
    repository.stage("clean\n")
    repository.commit_unchecked()
    repository.words_file.unlink()
    assert repository.push(PUBLIC_REMOTE).returncode == 1
    assert repository.push(CLIENT_REMOTE).returncode == 0
