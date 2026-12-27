from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

from rebuild_job_record import state_directory

BUILT_SOURCE_NAME = "built-source.json"
CURRENT_SYSTEM = Path("/run/current-system")
SOURCE_CHECKOUTS = (Path.home() / ".dotfiles", Path.home() / "zanoni-system")


def checkout_content(checkout: Path) -> bytes:
    content = b""
    for arguments in (["rev-parse", "HEAD"], ["diff", "HEAD", "--submodule=diff"]):
        content += subprocess.run(
            ["git", "-C", str(checkout), *arguments], capture_output=True, check=True
        ).stdout
    return content


def source_fingerprint(arguments: list[str]) -> str | None:
    digest = hashlib.sha256(json.dumps(arguments).encode())
    try:
        for checkout in SOURCE_CHECKOUTS:
            if (checkout / ".git").exists():
                digest.update(checkout_content(checkout))
    except (OSError, subprocess.CalledProcessError):
        return None
    return digest.hexdigest()


def live_system() -> str:
    return os.path.realpath(CURRENT_SYSTEM)


def record_built_source(fingerprint: str | None, system: str | None) -> None:
    (state_directory() / BUILT_SOURCE_NAME).write_text(
        json.dumps({"fingerprint": fingerprint, "system": system})
    )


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
