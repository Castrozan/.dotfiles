import re

STATUS_STATES = {"idle", "working", "done", "blocked", "error"}
UNSAFE_NAME = re.compile(r"[^a-z0-9_-]")
CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def status_report(status, agent):
    if status not in STATUS_STATES:
        return ""
    application = UNSAFE_NAME.sub("", (agent or "agent").lower()) or "agent"
    return f"\x1b]7501;state={status}:app={application}\x1b\\"


def title_report(title):
    return "\x1b]0;" + CONTROL.sub("", title or "") + "\x1b\\"


def screen_frame(text, rows):
    lines = text.replace("\r\n", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    visible = lines[-rows:] if rows > 0 else lines
    body = "\r\n".join(line + "\x1b[0m\x1b[K" for line in visible)
    return "\x1b[?2026h\x1b[?25l\x1b[?7l\x1b[H" + body + "\x1b[J\x1b[?2026l"
