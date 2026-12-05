import importlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest


SCRIPTS = Path(__file__).resolve().parents[2] / "scripts/nixos-staged-rebuild"


@pytest.fixture
def staged_orphans(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(SCRIPTS)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    return importlib.import_module("staged_orphans")


def exited_process_id():
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    process.wait()
    return process.pid


def make_staging_directory(parent, suffix):
    directory = parent / f"dotfiles-rebuild-staged-{suffix}"
    directory.mkdir()
    (directory / "system").symlink_to("/nix/store/missing")
    return directory


def test_removes_only_staging_directories_whose_owner_has_exited(
    staged_orphans, tmp_path
):
    running = make_staging_directory(tmp_path, f"{os.getpid()}-abcd1234")
    exited = make_staging_directory(tmp_path, f"{exited_process_id()}-efgh5678")
    unowned = make_staging_directory(tmp_path, "z2b3ij68")
    unrelated = tmp_path / "dotfiles-rebuild-prefetch.1LUsrBGA"
    unrelated.mkdir()

    staged_orphans.remove_orphaned_staging_directories()

    assert running.is_dir()
    assert not exited.exists()
    assert not unowned.exists()
    assert unrelated.is_dir()
