from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import NamedTuple

CHECK_TIMEOUT_SECONDS = 300
OVER_BUDGET = re.compile(r"(\w+) has (\d+) tests and its budget is (\d+)")
LISTED_FILE = re.compile(r"^  (\S+)  (\(.*)$", re.MULTILINE)
STORE_PATH = re.compile(r"/nix/store/[a-z0-9]{32}-")
NUMBER = re.compile(r"\d+")
BROKEN_TEST = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.MULTILINE)
TESTS_RAN_EXIT_CODES = {0, 1, 2}
REPOSITORY_WIDE_TESTS = (
    "agent-harness/hooks/runtime/__tests__/unit/dispatch/test_hook_subprocess_timeouts_are_shared.py",
    "agent-harness/hooks/runtime/__tests__/unit/dispatcher-performance/test_dispatcher_import_hygiene.py",
    "agent-harness/quality/evaluations/__tests__/unit/suites/test_skill_routing_suite.py",
)


class Failure(NamedTuple):
    key: str
    message: str


def failure_named(message: str) -> Failure:
    one_line = " ".join(message.split())
    return Failure(NUMBER.sub("#", one_line), one_line)


def with_unique_keys(failures: Iterable[Failure]) -> Iterator[Failure]:
    seen: Counter[str] = Counter()
    for failure in failures:
        seen[failure.key] += 1
        position = seen[failure.key]
        yield failure._replace(key=f"{failure.key} [{position}]")


def repository_check_failures(error: str) -> list[Failure]:
    over_budget = OVER_BUDGET.search(error)
    if over_budget:
        suite, count, budget = over_budget.groups()
        excess_tests = int(count) - int(budget)
        return [
            Failure(f"{suite} test over budget", over_budget.group())
        ] * excess_tests
    listed_files = LISTED_FILE.findall(error)
    if listed_files:
        return [
            Failure(f"line count of {path}", f"{path} is too long {size}")
            for path, size in listed_files
        ]
    command, _, detail = error.partition(": ")
    check = Path(command.split()[-1]).name if command.split() else "check"
    first_line = STORE_PATH.sub("", detail).strip().splitlines()[:1]
    return [failure_named(f"{check} {' '.join(first_line)}")]


def lint_failures(tree: Path, changed_paths: list[str]) -> Iterator[Failure]:
    selection = ["--", *changed_paths] if changed_paths else ["--base", "HEAD"]
    completed = subprocess.run(
        ["dotfiles-lint", "--json", *selection],
        cwd=tree,
        capture_output=True,
        text=True,
        timeout=CHECK_TIMEOUT_SECONDS,
    )
    report = json.loads(completed.stdout)
    for finding in report["newFindings"]:
        yield failure_named(
            f"{finding['rule']} in {finding['path']}: {finding['message']}"
        )
    for error in report["errors"]:
        yield from repository_check_failures(error)


def formatting_failures(tree: Path, changed_paths: list[str]) -> Iterator[Failure]:
    for path in changed_paths:
        if not path.endswith(".nix"):
            continue
        completed = subprocess.run(
            ["nixfmt", "--check", path],
            cwd=tree,
            capture_output=True,
            timeout=CHECK_TIMEOUT_SECONDS,
        )
        if completed.returncode:
            yield failure_named(f"nixfmt would reformat {path}")


def instruction_failures(tree: Path) -> Iterator[Failure]:
    completed = subprocess.run(
        [sys.executable, Path(__file__).with_name("instruction_failures.py"), tree],
        capture_output=True,
        text=True,
        timeout=CHECK_TIMEOUT_SECONDS,
        check=True,
    )
    yield from map(failure_named, completed.stdout.splitlines())


def repository_wide_test_failures(tree: Path) -> Iterator[Failure]:
    present_tests = [path for path in REPOSITORY_WIDE_TESTS if (tree / path).is_file()]
    if not present_tests:
        return
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-rfE", "-p", "no:cacheprovider"]
        + present_tests,
        cwd=tree,
        capture_output=True,
        text=True,
        timeout=CHECK_TIMEOUT_SECONDS,
    )
    if completed.returncode not in TESTS_RAN_EXIT_CODES:
        completed.check_returncode()
    for test in BROKEN_TEST.findall(completed.stdout):
        yield Failure(f"test {test}", f"{test} fails")


def tree_failures(tree: Path, changed_paths: list[str]) -> Iterator[Failure]:
    present_paths = [path for path in changed_paths if (tree / path).is_file()]
    yield from lint_failures(tree, present_paths)
    yield from formatting_failures(tree, present_paths)
    yield from instruction_failures(tree)
    yield from repository_wide_test_failures(tree)


def main() -> None:
    tree = Path(sys.argv[1]).resolve()
    changed_paths = Path(sys.argv[2]).read_text().splitlines()
    for failure in with_unique_keys(tree_failures(tree, changed_paths)):
        print(f"{failure.key}\t{failure.message}")


if __name__ == "__main__":
    main()
