import json
import plistlib
import selectors
import subprocess
import sys
import time


REX_PREFERENCES_DOMAIN = "com.superlogical.rex"
LAST_FOCUSED_SESSION_KEY = "Workspace.lastFocusedSession"
NEW_SESSION_WAIT_SECONDS = 5


def run_rex(rex, *arguments):
    return subprocess.run(
        [rex, "--autostart=false", *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def application_client_id(rex):
    listing = run_rex(rex, "client", "ls", "--json")
    if listing.returncode != 0:
        return None
    for client in json.loads(listing.stdout).get("clients", []):
        if client.get("info", {}).get("kind") == "app":
            return client["client_id"]
    return None


def session_ids(rex):
    listing = run_rex(rex, "ls", "--json")
    if listing.returncode != 0:
        return set()
    return {session["session_id"] for session in json.loads(listing.stdout)["sessions"]}


def last_focused_session_id():
    exported = subprocess.run(
        ["/usr/bin/defaults", "export", REX_PREFERENCES_DOMAIN, "-"],
        capture_output=True,
        check=False,
    )
    if exported.returncode != 0:
        return None
    stored = plistlib.loads(exported.stdout).get(LAST_FOCUSED_SESSION_KEY)
    if stored is None:
        return None
    return json.loads(stored).get("sessionID")


def created_session_id(event_lines, existing_session_ids, deadline):
    event_selector = selectors.DefaultSelector()
    event_selector.register(event_lines, selectors.EVENT_READ)
    while (remaining := deadline - time.monotonic()) > 0:
        if not event_selector.select(remaining):
            break
        line = event_lines.readline()
        if not line:
            break
        event = json.loads(line)
        if event.get("type") != "session_created":
            continue
        session_id = event["payload"]["session"]["session_id"]
        if session_id not in existing_session_ids:
            return session_id
    return None


def open_window_on_focused_session(rex, focused_session_id):
    client_id = application_client_id(rex)
    if client_id is None:
        subprocess.run(["/usr/bin/open", "/Applications/Rex.app"], check=False)
        return
    existing_session_ids = session_ids(rex)
    with subprocess.Popen(
        [rex, "--autostart=false", "events", "--all", "--json"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as event_stream:
        try:
            if run_rex(rex, "-C", client_id, "do", "client.window.new").returncode != 0:
                subprocess.run(["/usr/bin/open", "/Applications/Rex.app"], check=False)
                return
            new_session_id = created_session_id(
                event_stream.stdout,
                existing_session_ids,
                time.monotonic() + NEW_SESSION_WAIT_SECONDS,
            )
        finally:
            event_stream.terminate()
    if new_session_id is None or focused_session_id not in existing_session_ids:
        return
    selected = run_rex(
        rex, "-C", client_id, "do", "session.select", f"session_id={focused_session_id}"
    )
    if selected.returncode == 0:
        run_rex(rex, "kill", new_session_id)


if __name__ == "__main__":
    rex_command_line = sys.argv[1]
    requested_session_id = sys.argv[2] if len(sys.argv) > 2 else None
    open_window_on_focused_session(
        rex_command_line, requested_session_id or last_focused_session_id()
    )
