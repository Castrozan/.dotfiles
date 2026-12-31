import json
import os
import subprocess
import sys

BLOODDESK_LISTENING_ADDRESS = "00000000:527E"
TCP_LISTEN_STATE = "0A"


def blooddesk_is_running():
    return (
        subprocess.run(
            ["systemctl", "--user", "is-active", "--quiet", "blooddesk-host.service"]
        ).returncode
        == 0
    )


def blooddesk_is_listening():
    with open("/proc/net/tcp") as sockets:
        return any(
            fields[1] == BLOODDESK_LISTENING_ADDRESS and fields[3] == TCP_LISTEN_STATE
            for fields in map(str.split, sockets)
        )


def focused_screen():
    monitors = json.loads(subprocess.check_output(["hyprctl", "monitors", "-j"]))
    return next(monitor["name"] for monitor in monitors if monitor["focused"])


def main():
    if blooddesk_is_running() and not blooddesk_is_listening():
        print(f"[SELECTION]r/screen:{focused_screen()}")
        return
    picker = os.environ["HYPRLAND_SHARE_PICKER"]
    os.execv(picker, [picker, *sys.argv[1:]])


main()
