import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

LOCAL_APPLICATION_PROCESS_ID = 10270
REMOTE_APPLICATION_PROCESS_ID = 691
EXECUTABLE_BY_PROCESS_ID = {
    LOCAL_APPLICATION_PROCESS_ID: "/Applications/Rex.app/Contents/MacOS/Rex",
    REMOTE_APPLICATION_PROCESS_ID: "sshd-session: someone",
}
REMOTE_APPLICATION_CLIENT = {
    "client_id": "client:remote",
    "info": {"kind": "app", "label": "another-machine"},
    "principal": {"pid": REMOTE_APPLICATION_PROCESS_ID},
}
HANDSHAKING_CLIENT = {
    "client_id": "client:handshaking",
    "info": None,
    "principal": {"pid": LOCAL_APPLICATION_PROCESS_ID},
}
LOCAL_APPLICATION_CLIENT = {
    "client_id": "client:local",
    "info": {"kind": "app", "label": "this-machine"},
    "principal": {"pid": LOCAL_APPLICATION_PROCESS_ID},
}


@pytest.fixture
def window_opener():
    source = (
        Path(__file__).parents[2] / "scripts" / "open_rex_window_on_focused_session.py"
    )
    specification = importlib.util.spec_from_file_location(
        "open_rex_window_on_focused_session", source
    )
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def fake_commands(clients):
    executed = []

    def run_command(arguments, text=True):
        executed.append(arguments)
        if arguments[0] == "/bin/ps":
            executable = EXECUTABLE_BY_PROCESS_ID.get(int(arguments[-1]), "")
            return subprocess.CompletedProcess(arguments, 0, f"{executable}\n", "")
        if arguments[-3:] == ["client", "ls", "--json"]:
            listing = json.dumps({"clients": clients})
            return subprocess.CompletedProcess(arguments, 0, listing, "")
        return subprocess.CompletedProcess(arguments, 0, "", "")

    return run_command, executed


def test_only_the_local_application_receives_the_window(window_opener, monkeypatch):
    for clients, chosen_client_id in (
        ([REMOTE_APPLICATION_CLIENT, HANDSHAKING_CLIENT], None),
        (
            [REMOTE_APPLICATION_CLIENT, HANDSHAKING_CLIENT, LOCAL_APPLICATION_CLIENT],
            "client:local",
        ),
    ):
        run_command, _ = fake_commands(clients)
        monkeypatch.setattr(window_opener, "run_command", run_command)
        assert window_opener.local_application_client_id("rex") == chosen_client_id

    run_command, executed = fake_commands([REMOTE_APPLICATION_CLIENT])
    monkeypatch.setattr(window_opener, "run_command", run_command)
    window_opener.open_window_on_focused_session("rex", "session:focused")
    assert ["/usr/bin/open", "/Applications/Rex.app"] in executed


def test_a_hidden_local_application_is_brought_forward_with_its_new_window(
    window_opener, monkeypatch
):
    run_command, executed = fake_commands([LOCAL_APPLICATION_CLIENT])
    monkeypatch.setattr(window_opener, "run_command", run_command)
    monkeypatch.setattr(window_opener, "session_ids", lambda rex: set())
    monkeypatch.setattr(
        window_opener,
        "open_window_reporting_its_session",
        lambda rex, client_id, existing_session_ids: None,
    )
    window_opener.open_window_on_focused_session("rex", "session:focused")
    assert executed[-1] == ["/usr/bin/open", "/Applications/Rex.app"]
