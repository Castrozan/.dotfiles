import os
import stat
import sys
from contextlib import suppress
from pathlib import Path

DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_NOFOLLOW | os.O_NONBLOCK


def history_directory() -> Path:
    if sys.platform == "darwin":
        return Path("/var/db/dotfiles-observe")
    return Path("/var/lib/dotfiles-observe")


def _directory_path(directory: Path) -> Path:
    if sys.platform == "darwin" and directory == history_directory():
        return Path("/private") / directory.relative_to("/")
    return directory.absolute()


def _validate_directory(descriptor: int, create: bool) -> None:
    status = os.fstat(descriptor)
    if status.st_uid != 0 or status.st_mode & 0o022:
        raise PermissionError("launch history directory must be controlled by root")
    if create and stat.S_IMODE(status.st_mode) != 0o755:
        os.fchmod(descriptor, 0o755)


def _open_directory_entry(parent: int, name: str, create: bool) -> int:
    if create:
        with suppress(FileExistsError):
            os.mkdir(name, 0o755, dir_fd=parent)
    descriptor = os.open(name, DIRECTORY_FLAGS, dir_fd=parent)
    try:
        _validate_directory(descriptor, create)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def open_history_directory(directory: Path, create: bool) -> int:
    directory = _directory_path(directory)
    parent = os.open("/", DIRECTORY_FLAGS)
    try:
        for part in directory.parts[1:-1]:
            child = os.open(part, DIRECTORY_FLAGS, dir_fd=parent)
            os.close(parent)
            parent = child
        return _open_directory_entry(parent, directory.name, create)
    finally:
        os.close(parent)


def _create_history_file(directory: int, name: str, mode: int, owner: int) -> int:
    flags = FILE_FLAGS | os.O_RDWR | os.O_CREAT | os.O_EXCL
    descriptor = os.open(name, flags, 0o000, dir_fd=directory)
    try:
        os.fchown(descriptor, owner, 0)
        os.fchmod(descriptor, mode)
    except BaseException:
        os.close(descriptor)
        os.unlink(name, dir_fd=directory)
        raise
    return descriptor


def _validate_file(status: os.stat_result, mode: int, owner: int | None) -> None:
    if not stat.S_ISREG(status.st_mode) or status.st_nlink != 1:
        raise PermissionError(
            "launch history entry must be a regular file without hard links"
        )
    if stat.S_IMODE(status.st_mode) != mode or owner not in (None, status.st_uid):
        raise PermissionError("invalid launch history file permissions")


def open_history_file(
    directory: int, name: str, mode: int, owner: int | None = None
) -> int:
    flags = FILE_FLAGS | (os.O_RDONLY if owner is None else os.O_RDWR)
    try:
        descriptor = os.open(name, flags, dir_fd=directory)
    except FileNotFoundError:
        if owner is None:
            raise
        return _create_history_file(directory, name, mode, owner)
    try:
        status = os.fstat(descriptor)
        _validate_file(status, mode, owner)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor
