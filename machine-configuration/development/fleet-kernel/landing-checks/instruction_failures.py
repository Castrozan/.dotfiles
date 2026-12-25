from __future__ import annotations

import sys
from collections.abc import Iterator
from itertools import chain
from pathlib import Path

TREE = Path(sys.argv[1])
sys.path.insert(0, str(TREE / "agent-harness/quality/evaluations"))

from instructions.ai_instruction_repository_format import (  # noqa: E402
    repository_instruction_format_violations,
)
from instructions.instruction_surface_prose import over_length_lines  # noqa: E402
from instructions.instruction_surface_scanner import (  # noqa: E402
    REPO_ROOT,
    every_linted_markdown_file,
)

MAXIMUM_INSTRUCTION_FILE_LINES = 200


def format_failures() -> Iterator[str]:
    for path, messages in repository_instruction_format_violations().items():
        yield from (f"instruction format in {path}: {message}" for message in messages)


def length_failures(path: Path) -> Iterator[str]:
    relative_path = path.relative_to(REPO_ROOT)
    for _ in over_length_lines(path):
        yield f"instruction line too long in {relative_path}"
    line_count = len(path.read_text().splitlines())
    if line_count > MAXIMUM_INSTRUCTION_FILE_LINES:
        yield (
            f"{relative_path} has {line_count} lines, "
            f"the limit is {MAXIMUM_INSTRUCTION_FILE_LINES}"
        )


def main() -> None:
    lengths = map(length_failures, every_linted_markdown_file())
    for failure in chain(format_failures(), chain.from_iterable(lengths)):
        print(failure)


if __name__ == "__main__":
    main()
