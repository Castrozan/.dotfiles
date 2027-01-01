import os
import shutil
import subprocess
import sys
from pathlib import Path

OPTIONS_TAKING_A_VALUE = (
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--config-env",
    "--attr-source",
)


def count_global_arguments(arguments: list[str]) -> int:
    position = 0
    while position < len(arguments) and arguments[position].startswith("-"):
        position += 2 if arguments[position] in OPTIONS_TAKING_A_VALUE else 1
    return position


def find_repository_folders(global_arguments: list[str]) -> tuple[Path, Path] | None:
    answer = subprocess.run(
        ["git", *global_arguments, "rev-parse", "--show-toplevel", "--show-prefix"],
        capture_output=True,
        text=True,
    )
    lines = answer.stdout.split("\n")
    if answer.returncode or len(lines) < 2:
        return None
    return Path(lines[0]), Path(lines[0]) / lines[1]


def create_worktrees_folder(arguments: list[str], folder: Path) -> None:
    for argument in arguments:
        if ".worktrees" in Path(argument).parts[:-1]:
            (folder / argument).parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    arguments = sys.argv[1:]
    subcommand = count_global_arguments(arguments)
    before, after = arguments[:subcommand], arguments[subcommand + 2 :]
    folders = None
    if arguments[subcommand : subcommand + 2] == ["worktree", "add"]:
        folders = find_repository_folders(before)
    if folders and (folders[0] / "Cargo.lock").is_file() and shutil.which("git-sap"):
        create_worktrees_folder(after, folders[1])
        arguments = [*before, "sap", "add", *after]
    os.execvp("git", ["git", *arguments])


if __name__ == "__main__":
    main()
