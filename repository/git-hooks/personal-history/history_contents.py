from __future__ import annotations

import subprocess
from collections.abc import Iterable, Iterator
from typing import NamedTuple

GIT_TIMEOUT_SECONDS = 120
RECORD_SEPARATOR = "\x1e"
FIELD_SEPARATOR = "\x1f"
PATCH_OPTIONS = ("--no-ext-diff", "--no-textconv", "--no-color", "-M")


class SignedRecord(NamedTuple):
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
        timeout=GIT_TIMEOUT_SECONDS,
    ).stdout


def _hunk_marker_width(line: str) -> int | None:
    if line.startswith("@@"):
        return len(line) - len(line.lstrip("@")) - 1
    return 0 if line.startswith("diff --") else None


def added_lines(patch_lines: Iterable[str]) -> Iterator[str]:
    marker_width = 0
    for line in patch_lines:
        starting_width = _hunk_marker_width(line)
        if starting_width is not None:
            marker_width = starting_width
        elif "+" in line[:marker_width]:
            yield line[marker_width:]


def commits_in(revisions: list[str]) -> Iterator[SignedRecord]:
    log = git(
        "log", "--format=%x1e%h%x1f%an <%ae>%x1f%cn <%ce>%x1f%B", *revisions, "--"
    )
    for record in log.split(RECORD_SEPARATOR)[1:]:
        yield SignedRecord(*record.split(FIELD_SEPARATOR, 3))


def _lines_by_commit(
    revisions: list[str], *listing: str
) -> Iterator[tuple[str, list[str]]]:
    log = git("log", "--format=%x1e%h", *PATCH_OPTIONS, *listing, *revisions, "--")
    for record in log.split(f"\n{RECORD_SEPARATOR}"):
        commit_name, *lines = record.lstrip(RECORD_SEPARATOR).split("\n")
        yield commit_name, lines


def texts_in(revisions: list[str]) -> Iterator[tuple[str, str]]:
    for commit in commits_in(revisions):
        yield f"{commit.label}: commit metadata", "\n".join(commit[1:])
    for name, paths in _lines_by_commit(revisions, "--name-only", "--diff-filter=AR"):
        yield f"{name}: new path", "\n".join(paths)
    for name, lines in _lines_by_commit(revisions, "-p", "--cc", "--unified=0"):
        yield f"{name}: added line", "\n".join(added_lines(lines))


def staged_texts() -> Iterator[tuple[str, str]]:
    staged_diff = ("diff", "--cached", *PATCH_OPTIONS)
    yield "staged path", git(*staged_diff, "--name-only", "--diff-filter=AR")
    patch = git(*staged_diff, "--unified=0")
    yield "staged line", "\n".join(added_lines(patch.split("\n")))


def annotated_tags(object_name: str) -> Iterator[SignedRecord]:
    while git("cat-file", "-t", object_name).strip() == "tag":
        headers, _, message = git("cat-file", "tag", object_name).partition("\n\n")
        fields = dict(line.split(" ", 1) for line in headers.splitlines())
        tagger = fields.get("tagger", "no tagger 0 +0000").rsplit(" ", 2)[0]
        yield SignedRecord(f"tag {fields['tag']}", tagger, tagger, message)
        object_name = fields["object"]
