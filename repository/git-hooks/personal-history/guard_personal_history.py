from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

from history_contents import (
    SignedRecord,
    annotated_tags,
    commits_in,
    git,
    staged_texts,
    texts_in,
)
from personal_repository_policy import (
    PERSONAL_IDENTITY_EMAIL,
    PERSONAL_IDENTITY_NAME,
    find_prohibited_word,
    is_personal_remote,
    is_public_personal_remote,
    read_prohibited_words,
    remote_urls_by_name,
)

PERSONAL_IDENTITY = f"{PERSONAL_IDENTITY_NAME} <{PERSONAL_IDENTITY_EMAIL}>"
REPORTED_VIOLATION_LIMIT = 10
VERBOSE_DIFF_SEPARATOR = "# ------------------------ >8 ------------------------"
IDENTITY_TRAILER_PATTERN = re.compile(
    r"^(?:co-authored-by|signed-off-by):\s*(?P<identity>.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
RULE = (
    "Blocked: Castrozan repositories carry only the Castrozan identity, and public "
    "ones never name a client."
)
REMEDY = (
    "Unset any local user.name and user.email, amend the listed commits, and move "
    "client details into private-configuration. A private repository is exempt from "
    "the client name check once private-repositories.txt lists it."
)


def identity_violations(records: Iterable[SignedRecord]) -> Iterator[str]:
    for record in records:
        trailers = IDENTITY_TRAILER_PATTERN.findall(record.message)
        signatures = [
            ("author", record.author),
            ("committer", record.committer),
            *(("trailer", identity) for identity in trailers),
        ]
        for role, identity in signatures:
            if identity != PERSONAL_IDENTITY:
                yield f"{record.label}: {role} is {identity}, not {PERSONAL_IDENTITY}"


def word_violations(labelled_texts: Iterable[tuple[str, str]]) -> Iterator[str]:
    prohibited_words = read_prohibited_words()
    for label, text in labelled_texts:
        word = find_prohibited_word(prohibited_words, text)
        if word:
            yield f"{label} contains the client name '{word}'"


def already_public_revisions(remote_name: str) -> list[str]:
    public_remotes = {
        name
        for name, url in remote_urls_by_name(os.curdir).items()
        if is_public_personal_remote(url)
    }
    return [f"--remotes={name}/*" for name in sorted({remote_name, *public_remotes})]


def pushed_references(reference_lines: Iterable[str]) -> Iterator[tuple[str, str]]:
    for reference_line in reference_lines:
        _, local_object, remote_reference, _ = reference_line.split()
        if local_object.strip("0"):
            yield local_object, remote_reference


def push_violations(
    remote_name: str, remote_url: str, reference_lines: Iterable[str]
) -> Iterator[str]:
    if not is_personal_remote(remote_url):
        return
    is_public = is_public_personal_remote(remote_url)
    for local_object, remote_reference in pushed_references(reference_lines):
        tags = list(annotated_tags(local_object))
        yield from identity_violations(tags)
        yield from identity_violations(commits_in([local_object, "--not", "--remotes"]))
        if is_public:
            published = already_public_revisions(remote_name)
            yield from word_violations([("reference name", remote_reference)])
            yield from word_violations((tag.label, "\n".join(tag[1:])) for tag in tags)
            yield from word_violations(texts_in([local_object, "--not", *published]))


def configured_identity(role: str) -> str:
    return git("var", f"GIT_{role}_IDENT").rsplit(" ", 2)[0]


def recorded_message(message_file: str) -> str:
    draft = Path(message_file).read_text(encoding="utf-8", errors="replace")
    kept_draft = draft.partition(VERBOSE_DIFF_SEPARATOR)[0]
    return re.sub(r"^#.*$", "", kept_draft, flags=re.MULTILINE)


def any_remote_matches(remote_kind: Callable[[str], bool]) -> bool:
    return any(map(remote_kind, remote_urls_by_name(os.curdir).values()))


def pending_commit(message: str) -> SignedRecord:
    author = configured_identity("AUTHOR")
    return SignedRecord(
        "this commit", author, configured_identity("COMMITTER"), message
    )


def commit_violations(message_file: str) -> list[str]:
    message = recorded_message(message_file)
    violations = []
    if any_remote_matches(is_personal_remote):
        violations += identity_violations([pending_commit(message)])
    if any_remote_matches(is_public_personal_remote):
        violations += word_violations([("commit message", message), *staged_texts()])
    return violations


def report(violations: list[str]) -> int:
    if not violations:
        return 0
    omitted_count = len(violations) - REPORTED_VIOLATION_LIMIT
    omission = [f"and {omitted_count} more"] if omitted_count > 0 else []
    listed = [
        f"  {line}" for line in [*violations[:REPORTED_VIOLATION_LIMIT], *omission]
    ]
    print("\n".join([RULE, *listed, REMEDY]), file=sys.stderr)
    return 1


def main(hook_name: str, *hook_arguments: str) -> int:
    try:
        if hook_name == "commit-msg":
            return report(commit_violations(*hook_arguments))
        return report(list(push_violations(*hook_arguments, sys.stdin)))
    except (OSError, subprocess.SubprocessError) as error:
        details = getattr(error, "stderr", None) or ""
        print(
            f"Blocked: the history guard cannot run: {error}\n{details}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
