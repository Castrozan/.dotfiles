import json
import pwd
import re
import subprocess
import threading
import time

COMMAND_TIMEOUT_SECONDS = 20
LONGEST_SHOWN_COMMAND = 160
PANE = re.compile(r"(?:^|\s)REX_BLOCK=(block:[0-9a-f-]+)")
NOTIFICATION_SCRIPT = (
    "on run argv",
    'display notification (item 1 of argv) with title "Memory guard"',
    "end run",
)


def gigabytes(size):
    return f"{size / 1024**3:.1f} GB"


def run(arguments):
    try:
        return subprocess.run(
            arguments,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as failure:
        return subprocess.CompletedProcess(arguments, 1, "", str(failure))


def record(event, **details):
    moment = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    print(json.dumps({"time": moment, "event": event, **details}), flush=True)


def shown_command(pid):
    command = run(["/bin/ps", "-ww", "-o", "command=", "-p", str(pid)]).stdout.strip()
    if len(command) > LONGEST_SHOWN_COMMAND:
        return command[:LONGEST_SHOWN_COMMAND] + "…"
    return command


def owning_pane(process, parents):
    pid = process.pid
    while pid and pid > 1:
        shown = run(["/bin/ps", "eww", "-o", "command=", "-p", str(pid)]).stdout
        panes = PANE.findall(shown)
        if panes:
            return panes[-1]
        pid = parents.get(pid)
    return None


class Messenger:
    def __init__(self, username):
        self.username = username
        self.as_user = [
            "/bin/launchctl",
            "asuser",
            str(pwd.getpwnam(username).pw_uid),
            "/usr/bin/sudo",
            f"--user={username}",
            "--set-home",
        ]

    def notify_person(self, text):
        script = [part for line in NOTIFICATION_SCRIPT for part in ("-e", line)]
        sent = run([*self.as_user, "/usr/bin/osascript", *script, text])
        if sent.returncode:
            record("notification_failed", reason=sent.stderr.strip())

    def tell_session(self, pane, text):
        program = f"/etc/profiles/per-user/{self.username}/bin/a2a"
        sent = run([*self.as_user, program, "send", "--sender", "memory-guard", pane, text])
        if sent.returncode:
            record("session_message_failed", pane=pane, reason=sent.stderr.strip())

    def deliver(self, pane, session_text, person_text):
        def send():
            self.notify_person(person_text)
            if pane:
                self.tell_session(pane, session_text)

        threading.Thread(target=send, daemon=True).start()
