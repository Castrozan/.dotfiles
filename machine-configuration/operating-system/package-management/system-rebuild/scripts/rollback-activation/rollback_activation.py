import os
import sys
from pathlib import Path

ACTIVATION_SCRIPT_NAME = "deploy-rs-activate"
UNUSED_CONFIRMATION_TIMEOUT_SECONDS = "0"
UNUSED_CONFIRMATION_DIRECTORY = "/tmp"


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
        UNUSED_CONFIRMATION_DIRECTORY,
    ]
    if action == "boot":
        return [*command, "--boot"]
    if previous_generation_is_restorable(profile_path, closure):
        return [*command, "--auto-rollback"]
    return command


def main():
    try:
        action, profile_path, closure = sys.argv[1:4]
        command = activation_command(
            os.environ["DEPLOY_RS_ACTIVATOR"], action, profile_path, closure
        )
    except (ValueError, KeyError) as error:
        print(f"error: rollback activation refused: {error}", file=sys.stderr)
        return 1
    if "--auto-rollback" not in command and action == "switch":
        print(
            ":: No other restorable generation in the profile; "
            "a failed activation will not roll back.",
            file=sys.stderr,
        )
    os.execv(command[0], command)


if __name__ == "__main__":
    sys.exit(main())
