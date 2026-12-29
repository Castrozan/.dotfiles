from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from rebuild_job_record import state_directory
from set_aside import revision_set_aside

DOTFILES_CHECKOUT = Path.home() / ".dotfiles"
MOVING_SOURCE_TYPES = ("github", "tarball")
READY_LOCK_NAME = "ready-packages.lock"
HELD_LOCK_NAME = "held-packages.lock"
SET_ASIDE_HELD_LOCK_NAME = "held-packages-set-aside.lock"
ATTEMPTED_LOCK_NAME = "attempted-packages.lock"
BUILT_PACKAGES_ROOT_NAME = "built-packages"
PACKAGE_BUILD_RECORD_NAME = "package-build.json"


def read_lock(name: str) -> dict | None:
    try:
        return json.loads((state_directory() / name).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def write_lock(name: str, lock: dict) -> Path:
    path = state_directory() / name
    pending_path = path.with_suffix(".pending")
    pending_path.write_text(json.dumps(lock, indent=2))
    pending_path.replace(path)
    return path


def committed_lock(revision: str = "HEAD") -> dict:
    return json.loads(
        subprocess.run(
            ["git", "-C", str(DOTFILES_CHECKOUT), "show", f"{revision}:flake.lock"],
            capture_output=True,
            check=True,
        ).stdout
    )


def dependency_inputs(lock: dict) -> dict:
    dependencies = lock["nodes"][lock["root"]]["inputs"]["dependencies"]
    return lock["nodes"][dependencies]["inputs"]


def resolved_input(lock: dict, name: str) -> dict:
    node = lock["nodes"][name]
    return {
        "locked": node.get("locked"),
        "inputs": {
            input_name: target
            if isinstance(target, list)
            else resolved_input(lock, target)
            for input_name, target in node.get("inputs", {}).items()
        },
    }


def moves_with_package_updates(node: dict) -> bool:
    original = node["original"]
    return original["type"] in MOVING_SOURCE_TYPES and "rev" not in original


def may_be_held(wanted_node: dict, ready_node: dict) -> bool:
    return wanted_node["original"] == ready_node["original"] and (
        moves_with_package_updates(wanted_node)
        or wanted_node["locked"] == ready_node["locked"]
    )


def held_inputs(wanted: dict, ready: dict | None) -> dict[str, str]:
    if ready is None:
        return {}
    ready_inputs = dependency_inputs(ready)
    held = {}
    for name, wanted_target in dependency_inputs(wanted).items():
        ready_target = ready_inputs.get(name)
        if not isinstance(wanted_target, str) or not isinstance(ready_target, str):
            continue
        if not may_be_held(
            wanted["nodes"][wanted_target], ready["nodes"][ready_target]
        ):
            continue
        if resolved_input(wanted, wanted_target) != resolved_input(ready, ready_target):
            held[name] = ready_target
    return held


def adopt_node(merged: dict, ready: dict, name: str) -> str:
    adopted_name = f"ready-{name}"
    if adopted_name not in merged["nodes"]:
        node = copy.deepcopy(ready["nodes"][name])
        merged["nodes"][adopted_name] = node
        for input_name, target in node.get("inputs", {}).items():
            if isinstance(target, str):
                node["inputs"][input_name] = adopt_node(merged, ready, target)
    return adopted_name


def lock_with_held_packages(wanted: dict, ready: dict, held: dict[str, str]) -> dict:
    merged = copy.deepcopy(wanted)
    inputs = dependency_inputs(merged)
    for name, ready_target in held.items():
        inputs[name] = adopt_node(merged, ready, ready_target)
    return merged


def package_set_identity(lock: dict) -> str:
    moving = {
        name: resolved_input(lock, target)
        for name, target in dependency_inputs(lock).items()
        if isinstance(target, str) and moves_with_package_updates(lock["nodes"][target])
    }
    return hashlib.sha256(json.dumps(moving, sort_keys=True).encode()).hexdigest()


def held_package_names() -> list[str]:
    return list(held_inputs(committed_lock(), read_lock(READY_LOCK_NAME)))


def pending_update() -> dict | None:
    wanted = committed_lock()
    return wanted if held_inputs(wanted, read_lock(READY_LOCK_NAME)) else None


def wanted_lock() -> dict:
    revision = os.environ.get("REBUILD_SOURCE_REVISION")
    if revision:
        return committed_lock(revision)
    return json.loads((DOTFILES_CHECKOUT / "flake.lock").read_text())


def hold() -> None:
    is_background_build = bool(os.environ.get("REBUILD_PACKAGES_ROOT"))
    if not is_background_build:
        (state_directory() / ATTEMPTED_LOCK_NAME).unlink(missing_ok=True)
    wanted = wanted_lock()
    ready = read_lock(READY_LOCK_NAME)
    held = held_inputs(wanted, ready)
    if not held:
        if not is_background_build:
            write_lock(ATTEMPTED_LOCK_NAME, wanted)
        return
    print(
        f":: Changed packages are not built yet, so this keeps: {', '.join(held)}",
        file=sys.stderr,
    )
    held_lock_name = SET_ASIDE_HELD_LOCK_NAME if is_background_build else HELD_LOCK_NAME
    print(write_lock(held_lock_name, lock_with_held_packages(wanted, ready, held)))


def record_ready() -> None:
    attempted = state_directory() / ATTEMPTED_LOCK_NAME
    if attempted.exists():
        attempted.replace(state_directory() / READY_LOCK_NAME)
        if revision_set_aside() is not None:
            return
        (state_directory() / BUILT_PACKAGES_ROOT_NAME).unlink(missing_ok=True)
        (state_directory() / PACKAGE_BUILD_RECORD_NAME).unlink(missing_ok=True)


if __name__ == "__main__":
    {"hold": hold, "record-ready": record_ready}[sys.argv[1]]()
