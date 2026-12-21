import json
import plistlib
import selectors
import subprocess
import sys
import time


REX_APPLICATION_PATH = "/Applications/Rex.app"
REX_PREFERENCES_DOMAIN = "com.superlogical.rex"
LAST_FOCUSED_SESSION_KEY = "Workspace.lastFocusedSession"
NEW_SESSION_WAIT_SECONDS = 5
COMMAND_TIMEOUT_SECONDS = 10


def run_command(arguments, text=True):
    return subprocess.run(
        arguments,
        capture_output=True,
        text=text,
        check=False,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )


def run_rex(rex, *arguments):
    return run_command([rex, "--autostart=false", *arguments])


def open_rex_application():
    run_command(["/usr/bin/open", REX_APPLICATION_PATH])


def process_executable_path(process_id):
    listing = run_command(["/bin/ps", "-o", "comm=", "-p", str(process_id)])
    return listing.stdout.strip() if listing.returncode == 0 else ""


def is_local_application_client(client):
    if (client.get("info") or {}).get("kind") != "app":
        return False
    process_id = (client.get("principal") or {}).get("pid")
    return process_id is not None and process_executable_path(process_id).startswith(
        f"{REX_APPLICATION_PATH}/"
    )


def local_application_client_id(rex):
    listing = run_rex(rex, "client", "ls", "--json")
    if listing.returncode != 0:
        return None
    clients = json.loads(listing.stdout).get("clients", [])
    return next(
        (
            client["client_id"]
            for client in clients
            if is_local_application_client(client)
        ),
        None,
    )


def session_ids(rex):
    listing = run_rex(rex, "ls", "--json")
    if listing.returncode != 0:
        return set()
    return {session["session_id"] for session in json.loads(listing.stdout)["sessions"]}


def last_focused_session_id():
    exported = run_command(
        ["/usr/bin/defaults", "export", REX_PREFERENCES_DOMAIN, "-"], text=False
    )
    if exported.returncode != 0:
        return None
    return session_id_from_preferences(exported.stdout)


def session_id_from_preferences(preferences):
    try:
        stored = plistlib.loads(preferences).get(LAST_FOCUSED_SESSION_KEY)
        record = json.loads(stored)
    except (ValueError, TypeError, plistlib.InvalidFileException):
        return None
    if not isinstance(record, dict):
        return None
    session_id = record.get("sessionID")
    return (
        session_id
        if isinstance(session_id, str) and session_id.startswith("session:")
        else None
    )


def events_until(event_lines, deadline):
    event_selector = selectors.DefaultSelector()
    event_selector.register(event_lines, selectors.EVENT_READ)
    while (remaining := deadline - time.monotonic()) > 0 and event_selector.select(
        remaining
    ):
        line = event_lines.readline()
        if not line:
            return
        yield json.loads(line)


def created_session_id(event_lines, existing_session_ids, deadline):
    created_sessions = (
        event["payload"]["session"]["session_id"]
        for event in events_until(event_lines, deadline)
        if event.get("type") == "session_created"
    )
    return next(
        (
            session_id
            for session_id in created_sessions
            if session_id not in existing_session_ids
        ),
        None,
    )


def open_window_reporting_its_session(rex, client_id, existing_session_ids):
    with subprocess.Popen(
        [rex, "--autostart=false", "events", "--all", "--json"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as event_stream:
        try:
            if run_rex(rex, "-C", client_id, "do", "client.window.new").returncode != 0:
                return None
            return created_session_id(
                event_stream.stdout,
                existing_session_ids,
                time.monotonic() + NEW_SESSION_WAIT_SECONDS,
            )
        finally:
            event_stream.terminate()


def show_focused_session_instead(rex, client_id, focused_session_id, new_session_id):
    selected = run_rex(
        rex, "-C", client_id, "do", "session.select", f"session_id={focused_session_id}"
    )
    if selected.returncode == 0:
        run_rex(rex, "kill", new_session_id)


def open_window_on_focused_session(rex, focused_session_id):
    client_id = local_application_client_id(rex)
    if client_id is not None:
        existing_session_ids = session_ids(rex)
        new_session_id = open_window_reporting_its_session(
            rex, client_id, existing_session_ids
        )
        if new_session_id and focused_session_id in existing_session_ids:
            show_focused_session_instead(
                rex, client_id, focused_session_id, new_session_id
            )
    open_rex_application()


if __name__ == "__main__":
    if sys.argv[1:] == ["--print-focused-session"]:
        focused_session = last_focused_session_id()
        if not focused_session:
            sys.exit(1)
        print(focused_session)
        sys.exit(0)
    rex_command_line = sys.argv[1]
    requested_session_id = sys.argv[2] if len(sys.argv) > 2 else None
    open_window_on_focused_session(
        rex_command_line, requested_session_id or last_focused_session_id()
    )
