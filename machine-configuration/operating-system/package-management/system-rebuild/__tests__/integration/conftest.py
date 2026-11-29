import os
import shutil
import sys
from pathlib import Path

import pytest

from rebuild_boot_fixture import build_rebuild_boot_environment

REPOSITORY_ROOT = Path(__file__).resolve().parents[6]


@pytest.fixture
def rebuild_boot_environment(managed_rebuild_environment, tmp_path):
    return build_rebuild_boot_environment(managed_rebuild_environment, tmp_path)


@pytest.fixture
def managed_rebuild_environment(tmp_path):
    helper_source = REPOSITORY_ROOT / "agent-harness/session-control"
    for name in (
        "exclusive-run-lock.sh",
        "exclusive_run_lock.py",
        "exclusive_run_scope.py",
        "exclusive_run_owner.py",
        "exclusive_run_diagnostics.py",
    ):
        shutil.copyfile(helper_source / name, tmp_path / name)
    shutil.copytree(helper_source / "agent_session", tmp_path / "agent_session")
    helper = tmp_path / "exclusive-run-lock.sh"
    helper.write_text(
        helper.read_text().replace('"/tmp/dotfiles-', f'"{tmp_path}/dotfiles-')
    )
    return {
        **os.environ,
        "EXCLUSIVE_RUN_LOCK_HELPER": str(helper),
        "EXCLUSIVE_RUN_SCOPE_PYTHON": sys.executable,
        "SYSTEM_REBUILD_LOCK_GUARD": str(
            REPOSITORY_ROOT
            / "machine-configuration/operating-system/package-management/system-rebuild/scripts/system-rebuild-lock"
        ),
        "DARWIN_REBUILD_SHELL": shutil.which("bash"),
        "DARWIN_REBUILD_ENTRYPOINT": "/run/current-system/sw/bin/darwin-rebuild",
    }
