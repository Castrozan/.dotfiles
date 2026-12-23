from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import NamedTuple

from personal_repository_policy import (
    PERSONAL_IDENTITY_EMAIL,
    PERSONAL_IDENTITY_NAME,
    find_prohibited_word,
    is_personal_remote,
    is_public_personal_remote,
    read_prohibited_words,
    remote_urls_by_name,
    resolve_prohibited_words_file,
)

PERSONAL_IDENTITY = f"{PERSONAL_IDENTITY_NAME} <{PERSONAL_IDENTITY_EMAIL}>"
REPORTED_VIOLATION_LIMIT = 10
RECORD_SEPARATOR = "\x1e"
FIELD_SEPARATOR = "\x1f"
VERBOSE_DIFF_SEPARATOR = "# ------------------------ >8 ------------------------"
IDENTITY_TRAILER_PATTERN = re.compile(
    r"^(?:co-authored-by|signed-off-by):\s*(?P<identity>.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
PATCH_OPTIONS = ("--no-ext-diff", "--no-textconv", "--no-color", "-M")


class Commit(NamedTuple):
    label: str
    author: str
    committer: str
    message: str


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments],
        capture_output=True,
        check=True,
        encoding="utf-8",
        errors="replace",
    ).stdout


def added_lines(patch_lines: Iterable[str]) -> Iterator[str]:
    inside_hunk = False
    marker_width = 1
    for line in patch_lines:
        if line.startswith("diff --"):
            inside_hunk = False
        elif line.startswith("@@"):
            inside_hunk = True
            marker_width = len(line) - len(line.lstrip("@")) - 1
        elif inside_hunk and "+" in line[:marker_width]:
            yield line[marker_width:]


def identity_violations(commit: Commit) -> Iterator[str]:
    signatures = [
        ("author", commit.author),
        ("committer", commit.committer),
        *(
            ("trailer", trailer["identity"])
            for trailer in IDENTITY_TRAILER_PATTERN.finditer(commit.message)
        ),
    ]
    for role, identity in signatures:
        if identity != PERSONAL_IDENTITY:
            yield f"{commit.label}: {role} is {identity}, not {PERSONAL_IDENTITY}"


def word_violations(
    prohibited_words: list[str], labelled_texts: Iterable[tuple[str, str]]
) -> Iterator[str]:
    for label, text in labelled_texts:
        word = find_prohibited_word(prohibited_words, text)
        if word:
            yield f"{label} contains the client name '{word}'"


def pushed_commits(revisions: list[str]) -> Iterator[Commit]:
    log = git(
        "log",
        "--format=%x1e%h%x1f%an <%ae>%x1f%cn <%ce>%x1f%B",
        *revisions,
    )
    for record in log.split(RECORD_SEPARATOR)[1:]:
        yield Commit(*record.split(FIELD_SEPARATOR, 3))


def pushed_texts(revisions: list[str]) -> Iterator[tuple[str, str]]:
    for commit in pushed_commits(revisions):
        yield (
            f"{commit.label}: commit metadata",
            f"{commit.author}\n{commit.committer}\n{commit.message}",
        )
    for listing, label in (
        (("--name-only", "--diff-filter=AR"), "new path"),
        (("-p", "--cc", "--unified=0"), "added line"),
    ):
        log = git("log", "--format=%x1e%h", *PATCH_OPTIONS, *listing, *revisions)
        for record in log.split(f"\n{RECORD_SEPARATOR}"):
            commit_name, *lines = record.lstrip(RECORD_SEPARATOR).split("\n")
            texts = lines if label == "new path" else added_lines(lines)
            yield from ((f"{commit_name}: {label}", text) for text in texts)


def staged_texts() -> Iterator[tuple[str, str]]:
    staged_diff = ("diff", "--cached", *PATCH_OPTIONS)
    for path in git(*staged_diff, "--name-only", "--diff-filter=AR").splitlines():
        yield "staged path", path
    for line in added_lines(git(*staged_diff, "--unified=0").split("\n")):
        yield "staged line", line


def tag_objects(object_name: str) -> Iterator[Commit]:
    while git("cat-file", "-t", object_name).strip() == "tag":
        headers, _, message = git("cat-file", "tag", object_name).partition("\n\n")
        fields = dict(line.split(" ", 1) for line in headers.splitlines())
        tagger = fields.get("tagger", "no tagger 0 +0000").rsplit(" ", 2)[0]
        yield Commit(f"tag {fields['tag']}", tagger, tagger, message)
        object_name = fields["object"]


def names_of_public_personal_remotes(remotes: dict[str, str]) -> list[str]:
    return [name for name, url in remotes.items() if is_public_personal_remote(url)]


def push_violations(
    remote_name: str, remote_url: str, reference_lines: Iterable[str]
) -> Iterator[str]:
    remotes = remote_urls_by_name(os.curdir)
    published_remotes = {remote_name, *names_of_public_personal_remotes(remotes)}
    published = [f"--remotes={name}/*" for name in sorted(published_remotes)]
    is_public = is_public_personal_remote(remote_url)
    prohibited_words = read_prohibited_words() if is_public else []
    for reference_line in reference_lines:
        _, local_object, remote_reference, _ = reference_line.split()
        if not local_object.strip("0"):
            continue
        tags = list(tag_objects(local_object))
        for commit in [
            *tags,
            *pushed_commits([local_object, "--not", "--remotes"]),
        ]:
            yield from identity_violations(commit)
        if is_public:
            yield from word_violations(
                prohibited_words,
                [
                    ("reference name", remote_reference),
                    *((tag.label, f"{tag.author}\n{tag.message}") for tag in tags),
                ],
            )
            yield from word_violations(
                prohibited_words, pushed_texts([local_object, "--not", *published])
            )


def configured_identity(role: str) -> str:
    return git("var", f"GIT_{role}_IDENT").rsplit(" ", 2)[0]


def recorded_message(message_file: str) -> str:
    draft = Path(message_file).read_text(encoding="utf-8", errors="replace")
    kept_draft = draft.partition(VERBOSE_DIFF_SEPARATOR)[0]
    return "\n".join(
        line for line in kept_draft.splitlines() if not line.startswith("#")
    )


def commit_violations(message_file: str) -> Iterator[str]:
    remote_urls = remote_urls_by_name(os.curdir).values()
    if not any(map(is_personal_remote, remote_urls)):
        return
    message = recorded_message(message_file)
    yield from identity_violations(
        Commit(
            "this commit",
            configured_identity("AUTHOR"),
            configured_identity("COMMITTER"),
            message,
        )
    )
    if any(map(is_public_personal_remote, remote_urls)):
        yield from word_violations(
            read_prohibited_words(), [("commit message", message), *staged_texts()]
        )


def report(violations: list[str]) -> int:
    if not violations:
        return 0
    print(
        "Blocked: Castrozan repositories carry only the Castrozan identity, and "
        "public ones never name a client.",
        file=sys.stderr,
    )
    for violation in violations[:REPORTED_VIOLATION_LIMIT]:
        print(f"  {violation}", file=sys.stderr)
    if len(violations) > REPORTED_VIOLATION_LIMIT:
        print(
            f"  and {len(violations) - REPORTED_VIOLATION_LIMIT} more", file=sys.stderr
        )
    print(
        "Unset any local user.name and user.email, amend the listed commits, and "
        "move client details into private-configuration. A private repository is "
        "exempt from the client name check once private-repositories.txt lists it.",
        file=sys.stderr,
    )
    return 1


def main(arguments: list[str]) -> int:
    try:
        match arguments:
            case ["commit-msg", message_file]:
                return report(list(dict.fromkeys(commit_violations(message_file))))
            case ["pre-push", remote_name, remote_url]:
                if not is_personal_remote(remote_url):
                    return 0
                violations = push_violations(remote_name, remote_url, sys.stdin)
                return report(list(dict.fromkeys(violations)))
    except FileNotFoundError as error:
        print(
            f"Blocked: {resolve_prohibited_words_file()} must be readable before "
            f"anything reaches a public Castrozan repository ({error}).",
            file=sys.stderr,
        )
        return 1
    except subprocess.CalledProcessError as error:
        print(f"Blocked: {error}\n{error.stderr}", file=sys.stderr)
        return 1
    print("usage: guard_personal_history.py commit-msg|pre-push ...", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
