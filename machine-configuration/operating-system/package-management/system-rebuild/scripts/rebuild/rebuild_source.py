from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

from package_update import held_package_names
from rebuild_job_record import state_directory

BUILT_SOURCE_NAME = "built-source.json"
UNATTENDED_FAILURE_NAME = "unattended-failure.json"
CURRENT_SYSTEM = Path("/run/current-system")
SOURCE_CHECKOUTS = (Path.home() / ".dotfiles", Path.home() / "zanoni-system")


def checkout_content(checkout: Path) -> bytes:
    content = b""
    for arguments in (["rev-parse", "HEAD"], ["diff", "HEAD", "--submodule=diff"]):
        content += subprocess.run(
            ["git", "-C", str(checkout), *arguments], capture_output=True, check=True
        ).stdout
    return content


def checkout_revision(checkout: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()


def source_fingerprint(arguments: list[str]) -> str | None:
    digest = hashlib.sha256(json.dumps(arguments).encode())
    try:
        for checkout in SOURCE_CHECKOUTS:
            if (checkout / ".git").exists():
                digest.update(checkout_content(checkout))
        digest.update(json.dumps(sorted(held_package_names())).encode())
    except (OSError, subprocess.CalledProcessError):
        return None
    return digest.hexdigest()


def live_system() -> str:
    return os.path.realpath(CURRENT_SYSTEM)


def record_built_source(fingerprint: str | None, system: str | None) -> None:
    (state_directory() / BUILT_SOURCE_NAME).write_text(
        json.dumps(
            {
                "fingerprint": fingerprint,
                "system": system,
                "revision": checkout_revision(SOURCE_CHECKOUTS[0]),
            }
        )
    )


def record_unattended_failure(log_path: Path) -> None:
    (state_directory() / UNATTENDED_FAILURE_NAME).write_text(
        json.dumps({"revision": built_source()["revision"], "log": str(log_path)})
    )


def forget_unattended_failure() -> None:
    (state_directory() / UNATTENDED_FAILURE_NAME).unlink(missing_ok=True)


def built_source() -> dict[str, str | None]:
    try:
        return json.loads((state_directory() / BUILT_SOURCE_NAME).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {"fingerprint": None, "system": None}


def is_being_built(arguments: list[str]) -> bool:
    fingerprint = source_fingerprint(arguments)
    return fingerprint is not None and built_source()["fingerprint"] == fingerprint


def is_already_live(arguments: list[str]) -> bool:
    return is_being_built(arguments) and built_source()["system"] == live_system()
