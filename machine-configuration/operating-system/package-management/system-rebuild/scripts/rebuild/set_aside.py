from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from rebuild_job_record import state_directory

DOTFILES_CHECKOUT = Path.home() / ".dotfiles"
ENTRYPOINT_CHECKOUT = Path.home() / "zanoni-system"
CURRENT_SYSTEM = Path("/run/current-system")
LIVE_SOURCE_NAME = "live-source.json"
SET_ASIDE_NAME = "set-aside.json"
KEPT_REVISIONS = "refs/rebuild"


def git(*arguments: str, checkout: Path = DOTFILES_CHECKOUT) -> str | None:
    finished = subprocess.run(
        ["git", "-C", str(checkout), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    return finished.stdout.strip() if finished.returncode == 0 else None


def read_record(name: str) -> dict:
    try:
        return json.loads((state_directory() / name).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def write_record(name: str, record: dict) -> None:
    path = state_directory() / name
    pending_path = path.with_suffix(".pending")
    pending_path.write_text(json.dumps(record))
    pending_path.replace(path)


def update_record(name: str, **changes) -> None:
    write_record(name, {**read_record(name), **changes})


def keep_revision(name: str, revision: str) -> None:
    git("update-ref", f"{KEPT_REVISIONS}/{name}", revision)


def live_system() -> str:
    return os.path.realpath(CURRENT_SYSTEM)


def entrypoint_revision() -> str | None:
    if not (ENTRYPOINT_CHECKOUT / ".git").exists():
        return None
    return git("rev-parse", "HEAD", checkout=ENTRYPOINT_CHECKOUT)


def snapshot() -> str | None:
    revision = git("stash", "create") or git("rev-parse", "HEAD")
    if revision is None or git("diff", "--quiet", revision) is None:
        return None
    return revision


def is_committed(revision: str | None) -> bool:
    return revision is not None and revision == git("rev-parse", "HEAD")


def record_live_source(included: str | None, live: str | None) -> None:
    if included is None or live is None:
        (state_directory() / LIVE_SOURCE_NAME).unlink(missing_ok=True)
        return
    keep_revision("included", included)
    keep_revision("live", live)
    write_record(
        LIVE_SOURCE_NAME,
        {
            "included": included,
            "live": live,
            "system": live_system(),
            "entrypoint": entrypoint_revision(),
        },
    )


def can_leave_out(revision: str | None) -> bool:
    live_source = read_record(LIVE_SOURCE_NAME)
    return (
        revision is not None
        and bool(live_source)
        and live_source["system"] == live_system()
        and live_source["entrypoint"] == entrypoint_revision()
    )


def leave_out(revision: str, callers: list[str]) -> None:
    keep_revision("included", revision)
    keep_revision("set-aside", revision)
    update_record(LIVE_SOURCE_NAME, included=revision)
    waiting = read_record(SET_ASIDE_NAME).get("callers", [])
    write_record(
        SET_ASIDE_NAME,
        {"revision": revision, "callers": sorted({*waiting, *callers})},
    )


def revision_set_aside() -> str | None:
    record = read_record(SET_ASIDE_NAME)
    return None if record.get("is_built") else record.get("revision")


def failed_revision() -> str | None:
    return read_record(SET_ASIDE_NAME).get("failed_revision")


def try_newer_source() -> bool:
    newer = snapshot()
    if newer is None or newer == revision_set_aside():
        return False
    keep_revision("set-aside", newer)
    update_record(SET_ASIDE_NAME, revision=newer)
    return True


def take_waiting_callers() -> list[str]:
    record = read_record(SET_ASIDE_NAME)
    if record:
        update_record(SET_ASIDE_NAME, callers=[])
    return record.get("callers", [])


def everything_is_included() -> None:
    (state_directory() / SET_ASIDE_NAME).unlink(missing_ok=True)


def source_without_what_is_set_aside(wanted: str) -> str | None:
    live_source = read_record(LIVE_SOURCE_NAME)
    merged = git(
        "merge-tree",
        "--write-tree",
        f"--merge-base={live_source['included']}",
        live_source["live"],
        wanted,
    )
    if merged is None:
        return None
    revision = git(
        "commit-tree", merged.splitlines()[0], "-p", wanted, "-m", "rebuild source"
    )
    if revision is not None:
        keep_revision("candidate", revision)
    return revision
