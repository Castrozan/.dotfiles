import fcntl
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from active_system import (
    CURRENT_SYSTEM,
    activation_fingerprint,
    forget_active_system,
    is_already_active,
    record_active_system,
)

ACTIVATION_SCRIPT_NAME = "deploy-rs-activate"
UNUSED_CONFIRMATION_TIMEOUT_SECONDS = "0"
PHASE_VARIABLE = "REBUILD_PHASE_FILE"


def is_activatable(generation):
    return (Path(generation) / ACTIVATION_SCRIPT_NAME).is_file()


def previous_generation_is_restorable(profile_path, closure):
    profile = Path(profile_path)
    return is_activatable(profile) and profile.resolve() != Path(closure).resolve()


def activation_command(activator, action, profile_path, closure):
    if action not in ("switch", "boot"):
        raise ValueError(f"unknown activation action: {action}")
    if not is_activatable(closure):
        raise ValueError(f"{closure} carries no {ACTIVATION_SCRIPT_NAME} script")
    command = [
        activator,
        "activate",
        closure,
        "--profile-path",
        profile_path,
        "--confirm-timeout",
        UNUSED_CONFIRMATION_TIMEOUT_SECONDS,
        "--temp-path",
        tempfile.gettempdir(),
    ]
    if action == "boot":
        return [*command, "--boot"]
    if previous_generation_is_restorable(profile_path, closure):
        return [*command, "--auto-rollback"]
    return command


def switch(command, closure):
    fingerprint = activation_fingerprint(closure)
    forget_active_system()
    exit_status = subprocess.run(command).returncode
    if exit_status == 0:
        record_active_system(fingerprint)
    return exit_status


def refuse_interruption_from_now_on():
    if not os.environ.get(PHASE_VARIABLE):
        return
    with open(os.environ[PHASE_VARIABLE], "r+") as phase_file:
        fcntl.flock(phase_file, fcntl.LOCK_EX)
        phase_file.truncate()
        phase_file.write("activating")


def main():
    refuse_interruption_from_now_on()
    try:
        action, profile_path, closure = sys.argv[1:4]
        command = activation_command(
            os.environ["DEPLOY_RS_ACTIVATOR"], action, profile_path, closure
        )
    except (ValueError, KeyError) as error:
        print(f"error: rollback activation refused: {error}", file=sys.stderr)
        return 1
    if action == "boot":
        os.execv(command[0], command)
    if is_already_active(profile_path, closure):
        os.utime(CURRENT_SYSTEM, follow_symlinks=False)
        print(
            ":: This exact system is already active; nothing to activate. "
            "Run sudo /run/current-system/activate to repair drift.",
            file=sys.stderr,
        )
        return 0
    if "--auto-rollback" not in command:
        print(
            ":: No other restorable generation in the profile; "
            "a failed activation will not roll back.",
            file=sys.stderr,
        )
    return switch(command, closure)


if __name__ == "__main__":
    sys.exit(main())
