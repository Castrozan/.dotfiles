import os
import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[5]
GUARD_SCRIPT = (
    REPOSITORY_ROOT / "repository/git-hooks/personal-history/guard_personal_history.py"
)
POLICY_DIRECTORY = (
    REPOSITORY_ROOT / "agent-harness/hooks/runtime/pre-tool-use/prohibited-words-guard"
)
PUBLIC_REMOTE = "https://github.com/Castrozan/tool.git"
PRIVATE_REMOTE = "git@github.com:Castrozan/secrets.git"
CLIENT_REMOTE = "git@gitlab.example.com:team/tool.git"


class GuardedRepository:
    def __init__(self, directory):
        self.directory = directory / "checkout"
        self.directory.mkdir()
        self.words_file = directory / "prohibited-words.txt"
        self.words_file.write_text("acme\n", encoding="utf-8")
        (directory / "private-repositories.txt").write_text("secrets\n")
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
        hook = directory / "hooks" / "commit-msg"
        hook.parent.mkdir()
        hook.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{GUARD_SCRIPT}" commit-msg "$1"\n'
        )
        hook.chmod(0o755)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Castrozan")
        self.git("config", "user.email", "castro.lucas290@gmail.com")
        self.git("config", "core.hooksPath", str(hook.parent))

    def run(self, command, check=True, standard_input="", **environment):
        return subprocess.run(
            command,
            cwd=self.directory,
            env=self.environment | environment,
            input=standard_input,
            capture_output=True,
            text=True,
            check=check,
            timeout=30,
        )

    def git(self, *arguments, **options):
        return self.run(["git", *arguments], **options)

    def stage(self, content, path="notes.md"):
        (self.directory / path).write_text(content, encoding="utf-8")
        self.git("add", path)

    def commit_is_accepted(self, message="fix: change", *options, **identity):
        committed = self.git("commit", "-m", message, *options, check=False, **identity)
        return committed.returncode == 0

    def commit_unchecked(self, message="fix: change", **identity):
        self.git("commit", "--no-verify", "-m", message, **identity)

    def push_is_accepted(self, url, reference="refs/heads/main", source="HEAD"):
        local_object = self.git("rev-parse", source).stdout.strip()
        pushed = self.run(
            [sys.executable, str(GUARD_SCRIPT), "pre-push", "origin", url],
            check=False,
            standard_input=f"{reference} {local_object} {reference} {'0' * 40}\n",
        )
        assert pushed.returncode == 0 or pushed.stderr.startswith("Blocked: ")
        return pushed.returncode == 0


@pytest.fixture
def repository(tmp_path):
    return GuardedRepository(tmp_path)


@pytest.mark.parametrize("url", [PUBLIC_REMOTE, PRIVATE_REMOTE])
def test_only_the_personal_identity_signs_personal_history(repository, url):
    repository.git("remote", "add", "origin", url)
    repository.stage("clean\n")
    assert not repository.commit_is_accepted("fix: a", "--author=X <x@example.com>")
    assert not repository.commit_is_accepted("fix: a\n\nCo-authored-by: X <x@y.z>")
    for variable in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        repository.stage(f"{variable}\n")
        assert not repository.commit_is_accepted(**{variable: "someone"})
        repository.commit_unchecked(**{variable: "someone"})
        assert not repository.push_is_accepted(url)
        repository.git("update-ref", "refs/remotes/origin/main", "HEAD")
    repository.stage("signed\n")
    assert repository.commit_is_accepted()
    assert repository.push_is_accepted(url)


@pytest.mark.parametrize(
    ("message", "path", "content"),
    [
        ("fix: Acme outage", "notes.md", "clean\n"),
        ("fix: change", "acme.md", "clean\n"),
        ("fix: change", "notes.md", "clean\nhosted at ACME\n"),
    ],
)
def test_client_names_stay_out_of_public_history_even_when_removed_later(
    repository, message, path, content
):
    repository.git("remote", "add", "origin", PUBLIC_REMOTE)
    repository.stage(content, path)
    assert not repository.commit_is_accepted(message)
    repository.commit_unchecked(message)
    repository.git("mv", path, "renamed.md")
    repository.stage("clean again\n", "renamed.md")
    assert repository.commit_is_accepted("fix: change", "-v")
    assert not repository.push_is_accepted(PUBLIC_REMOTE)
    assert repository.push_is_accepted(PRIVATE_REMOTE)
    assert repository.push_is_accepted(CLIENT_REMOTE)
    repository.git("update-ref", "refs/remotes/origin/main", "HEAD")
    assert repository.push_is_accepted(PUBLIC_REMOTE)


def test_fetched_history_excuses_foreign_authors_but_not_client_names(repository):
    repository.git("remote", "add", "elsewhere", CLIENT_REMOTE)
    for content, accepted in (("clean\n", True), ("acme\n", False)):
        repository.stage(content)
        repository.commit_unchecked(GIT_AUTHOR_EMAIL="someone@example.com")
        repository.git("update-ref", "refs/remotes/elsewhere/main", "HEAD")
        assert repository.push_is_accepted(PUBLIC_REMOTE) is accepted


def test_merge_resolutions_references_and_tags_are_inspected(repository):
    repository.stage("base\n")
    repository.commit_unchecked()
    assert not repository.push_is_accepted(PUBLIC_REMOTE, "refs/heads/acme-fix")
    for tag, message, accepted in (("v1", "release", True), ("v2", "acme", False)):
        repository.git("tag", "-a", tag, "-m", message)
        assert (
            repository.push_is_accepted(PUBLIC_REMOTE, f"refs/tags/{tag}", tag)
            is accepted
        )
    repository.git("checkout", "-qb", "side")
    repository.stage("side\n")
    repository.commit_unchecked()
    repository.git("checkout", "-q", "main")
    repository.stage("main\n")
    repository.commit_unchecked()
    repository.git("merge", "side", check=False)
    repository.stage("acme\n")
    repository.commit_unchecked("fix: merge")
    assert not repository.push_is_accepted(PUBLIC_REMOTE)


def test_a_missing_word_list_blocks_only_public_pushes(repository):
    repository.stage("clean\n")
    repository.commit_unchecked()
    repository.words_file.unlink()
    assert not repository.push_is_accepted(PUBLIC_REMOTE)
    assert repository.push_is_accepted(CLIENT_REMOTE)
