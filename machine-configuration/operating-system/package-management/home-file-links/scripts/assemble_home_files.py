import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def is_within(root, path):
    return path == root or path.startswith(root + os.sep)


def place_link(source, target):
    if os.path.isdir(target):
        target = os.path.join(target, os.path.basename(source))
    os.symlink(source, target)


def place_directory(entry, target):
    if not entry["recursive"]:
        place_link(entry["source"], target)
        return
    os.makedirs(target, exist_ok=True)
    ignore_links = ["-ignorelinks"] if entry["ignorelinks"] else []
    subprocess.run(
        ["lndir", "-silent", *ignore_links, entry["source"], target], check=True
    )


def place_file(entry, target):
    source = entry["source"]
    executable = entry["executable"]
    if executable is None or os.access(source, os.X_OK) == executable:
        place_link(source, target)
        return
    shutil.copy(source, target)
    mode = os.stat(target).st_mode
    os.chmod(target, mode | 0o111 if executable else mode & ~0o111)


def assemble(entries, output):
    placed_targets = set()
    for entry in entries:
        relative_target = entry["target"]
        if relative_target in placed_targets:
            print(f"File conflict for file '{relative_target}'", file=sys.stderr)
            continue
        requested_target = os.path.join(output, relative_target)
        if os.path.exists(requested_target) and not os.path.isdir(requested_target):
            print(
                f"{relative_target} conflicts with recursively symlinked file",
                file=sys.stderr,
            )
            continue
        placed_targets.add(relative_target)
        target = os.path.realpath(requested_target)
        if not is_within(output, target):
            raise SystemExit(
                f"Error installing file '{relative_target}' outside $HOME"
            )
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.isdir(entry["source"]):
            place_directory(entry, target)
        else:
            place_file(entry, target)


def main():
    entries = json.loads(Path(sys.argv[1]).read_text())
    os.makedirs(sys.argv[2], exist_ok=True)
    assemble(entries, os.path.realpath(sys.argv[2]))


if __name__ == "__main__":
    main()
