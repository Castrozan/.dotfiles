import os
import shutil
import tempfile
from pathlib import Path

STAGING_DIRECTORY_PREFIX = "dotfiles-rebuild-staged-"


def staging_owner_is_alive(staging_directory):
    owner = staging_directory.name.removeprefix(STAGING_DIRECTORY_PREFIX)
    owner_process_id = owner.split("-", 1)[0]
    if not owner_process_id.isdigit():
        return False
    try:
        os.kill(int(owner_process_id), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def remove_orphaned_staging_directories():
    for staging_directory in Path(tempfile.gettempdir()).glob(
        STAGING_DIRECTORY_PREFIX + "*"
    ):
        if not staging_owner_is_alive(staging_directory):
            shutil.rmtree(staging_directory, ignore_errors=True)
