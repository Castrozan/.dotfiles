import fnmatch
import os
import sys
from pathlib import Path

HOME_MANAGER_LINK_PATTERN = "/nix/store/*-home-manager-files/*"


def relative_leaves(root):
    for directory, directory_names, file_names in os.walk(root):
        linked_directories = [
            name
            for name in directory_names
            if os.path.islink(os.path.join(directory, name))
        ]
        for name in file_names + linked_directories:
            yield os.path.relpath(os.path.join(directory, name), root)


def is_home_manager_link(target):
    return os.path.islink(target) and fnmatch.fnmatchcase(
        os.readlink(target), HOME_MANAGER_LINK_PATTERN
    )


def remove_empty_parents(home, relative_path):
    for parent in Path(relative_path).parents:
        if parent == Path("."):
            return
        try:
            os.rmdir(home / parent)
        except OSError:
            return


def remove_orphan_links(home, old_files, new_files):
    for relative_path in relative_leaves(old_files):
        if os.path.exists(new_files / relative_path):
            continue
        target = home / relative_path
        if is_home_manager_link(target):
            os.unlink(target)
            remove_empty_parents(home, relative_path)
        elif os.path.lexists(target):
            print(
                f"Path '{target}' does not link into a Home Manager generation."
                " Skipping delete.",
                file=sys.stderr,
            )


def replace_with_link(source, target):
    temporary_link = target.with_name(f".{target.name}.home-manager-{os.getpid()}")
    os.symlink(source, temporary_link)
    try:
        os.replace(temporary_link, target)
    except OSError:
        os.unlink(temporary_link)
        raise


def link_new_files(home, new_files, backup_extension):
    for relative_path in relative_leaves(new_files):
        source = new_files / relative_path
        target = home / relative_path
        if os.path.islink(target):
            if os.readlink(target) == str(source):
                continue
        elif os.path.exists(target):
            os.replace(target, f"{target}.{backup_extension}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
        replace_with_link(source, target)


def main():
    backup_extension = sys.argv[1]
    home = Path(sys.argv[2])
    new_files = Path(sys.argv[3]).resolve(strict=True)
    if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
        remove_orphan_links(home, Path(sys.argv[4]).resolve(strict=True), new_files)
    link_new_files(home, new_files, backup_extension)


if __name__ == "__main__":
    main()
