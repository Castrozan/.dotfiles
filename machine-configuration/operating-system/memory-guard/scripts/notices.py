import json
import os
import pwd
import subprocess
import threading
import time
from pathlib import Path

COMMAND_TIMEOUT_SECONDS = 20
LONGEST_SHOWN_COMMAND = 160
KEPT_NOTICES = Path("/var/run/memory-guard")
SECONDS_TO_KEEP_A_NOTICE = 60
NOTIFICATION_SCRIPT = (
    "on run argv",
    'display notification (item 1 of argv) with title "Memory guard"',
    "end run",
)


def gigabytes(size):
    return f"{size / 1024**3:.1f} GB"


def shortened(command_line):
    if len(command_line) > LONGEST_SHOWN_COMMAND:
        return command_line[:LONGEST_SHOWN_COMMAND] + "…"
    return command_line


def record(event, **details):
    moment = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    print(json.dumps({"time": moment, "event": event, **details}), flush=True)


def kill_notice(command_line, footprint, physical_memory):
    return (
        "\n[memory guard] This Mac's automatic memory guard killed this command: "
        f"it held {gigabytes(footprint)}, most of it in `{command_line}`, while the "
        f"Mac, with {gigabytes(physical_memory)}, was running out of memory. Only the "
        "command was killed, not your session. Before running it again, make it hold "
        "less at once, such as by reading its input in pieces.\n"
    )


def leave_notice(output, owner, text):
    os.seteuid(owner)
    try:
        descriptor = os.open(
            output.path,
            os.O_WRONLY | os.O_APPEND | os.O_NOCTTY | os.O_NONBLOCK,
        )
        try:
            opened = os.fstat(descriptor)
            if (opened.st_dev, opened.st_ino) != (output.device, output.inode):
                return False
            os.write(descriptor, text.encode())
            return True
        finally:
            os.close(descriptor)
    except OSError:
        return False
    finally:
        os.seteuid(0)


def keep_notice(unix_session, text):
    KEPT_NOTICES.mkdir(exist_ok=True)
    (KEPT_NOTICES / str(unix_session)).write_bytes(text.encode())


def drop_old_notices():
    for notice in KEPT_NOTICES.glob("*"):
        if time.time() - notice.stat().st_mtime > SECONDS_TO_KEEP_A_NOTICE:
            notice.unlink()


def show_notification(username, text):
    script = [part for line in NOTIFICATION_SCRIPT for part in ("-e", line)]
    try:
        shown = subprocess.run(
            [
                "/bin/launchctl",
                "asuser",
                str(pwd.getpwnam(username).pw_uid),
                "/usr/bin/sudo",
                f"--user={username}",
                "--set-home",
                "/usr/bin/osascript",
                *script,
                text,
            ],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as failure:
        record("notification_failed", reason=str(failure))
        return
    if shown.returncode:
        record("notification_failed", reason=shown.stderr.strip())


def notify_person(username, text):
    threading.Thread(
        target=show_notification, args=(username, text), daemon=True
    ).start()
