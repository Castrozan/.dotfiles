import sys
from pathlib import Path

VERIFICATION_DIRECTORY = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = VERIFICATION_DIRECTORY.parents[1]
POLICY_DIRECTORY = (
    REPOSITORY_ROOT / "agent-harness/hooks/runtime/pre-tool-use/directory-entries"
)
sys.path.insert(0, str(POLICY_DIRECTORY))
sys.path.insert(0, str(VERIFICATION_DIRECTORY))

from directory_entry_policy import (  # noqa: E402
    DIRECTORY_ENTRY_LIMIT,
    directory_entry_counts,
    directory_entry_violations,
)
from helpers.git_inventory import agent_harness_checkout  # noqa: E402
from repository_directory_entries import (  # noqa: E402
    directory_entry_ceilings,
    repository_entry_paths,
)


def _append_shrunk_ceiling_failures(failures, counts, ceilings):
    for directory, ceiling in sorted(ceilings.items()):
        if directory == ".":
            continue
        count = counts.get(directory, 0)
        if count < ceiling:
            action = (
                "remove its baseline entry"
                if count <= DIRECTORY_ENTRY_LIMIT
                else f"lower its ceiling to {count}"
            )
            failures.append(f"{directory} shrank from {ceiling} to {count}; {action}.")


def main():
    paths = repository_entry_paths(REPOSITORY_ROOT)
    if checkout := agent_harness_checkout(REPOSITORY_ROOT):
        paths.extend(
            f"{checkout.name}/{path}" for path in repository_entry_paths(checkout)
        )
    counts = directory_entry_counts(paths)
    ceilings = directory_entry_ceilings(REPOSITORY_ROOT)
    failures = [
        violation.describe()
        for violation in directory_entry_violations(counts, ceilings)
    ]
    _append_shrunk_ceiling_failures(failures, counts, ceilings)
    for failure in failures:
        print(failure, file=sys.stderr)
    if failures:
        return 1
    print(
        f"Directory entry check: OK ({len(ceilings)} existing ceilings; limit {DIRECTORY_ENTRY_LIMIT} elsewhere)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
