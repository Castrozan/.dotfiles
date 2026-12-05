import importlib.util
import io
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest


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


def event_stream_reading(lines):
    read_descriptor, write_descriptor = os.pipe()
    with os.fdopen(write_descriptor, "w") as writer:
        writer.write("".join(json.dumps(line) + "\n" for line in lines))
    return os.fdopen(read_descriptor)


def session_created(session_id):
    return {
        "type": "session_created",
        "payload": {"session": {"session_id": session_id}},
    }


def test_created_session_is_the_first_unknown_session_announced(window_opener):
    events = event_stream_reading(
        [
            {"type": "client_performed", "payload": {}},
            session_created("session:existing"),
            session_created("session:window"),
        ]
    )

    with events:
        created = window_opener.created_session_id(
            events, {"session:existing"}, time.monotonic() + 1
        )

    assert created == "session:window"


def test_no_created_session_when_the_stream_ends_first(window_opener):
    events = event_stream_reading([{"type": "client_performed", "payload": {}}])

    with events:
        created = window_opener.created_session_id(events, set(), time.monotonic() + 1)

    assert created is None


def opener_with_sessions(window_opener, monkeypatch, existing_session_ids):
    rex_calls = []

    def run_rex(rex, *arguments):
        rex_calls.append(arguments)
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr(window_opener, "run_rex", run_rex)
    monkeypatch.setattr(
        window_opener, "application_client_id", lambda rex: "client:app"
    )
    monkeypatch.setattr(window_opener, "session_ids", lambda rex: existing_session_ids)
    monkeypatch.setattr(
        window_opener, "created_session_id", lambda *arguments: "session:window"
    )
    monkeypatch.setattr(
        window_opener.subprocess,
        "Popen",
        MagicMock(
            return_value=MagicMock(
                __enter__=lambda self: SimpleNamespace(
                    stdout=io.StringIO(), terminate=lambda: None
                )
            )
        ),
    )
    return rex_calls


def test_window_moves_to_the_focused_session_and_drops_its_own(
    window_opener, monkeypatch
):
    rex_calls = opener_with_sessions(window_opener, monkeypatch, {"session:focused"})

    window_opener.open_window_on_focused_session("rex", "session:focused")

    assert rex_calls[-2:] == [
        ("-C", "client:app", "do", "session.select", "session_id=session:focused"),
        ("kill", "session:window"),
    ]


def test_window_keeps_its_session_when_the_focused_one_is_gone(
    window_opener, monkeypatch
):
    rex_calls = opener_with_sessions(window_opener, monkeypatch, {"session:other"})

    window_opener.open_window_on_focused_session("rex", "session:closed")

    assert ("kill", "session:window") not in rex_calls
