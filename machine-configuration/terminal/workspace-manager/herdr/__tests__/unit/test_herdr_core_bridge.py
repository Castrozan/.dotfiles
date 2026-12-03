import time

import pytest

from herdr_core_bridge import bridge, frame, input_keys, mirror, status_file
from herdr_core_bridge.input_keys import Action, InputDecoder


def keys(*names):
    return [Action("key", name) for name in names]


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"\r", keys("enter")),
        (b"\x1b", keys("esc")),
        (b"\x1b[A\x1b[B\x1bOC\x1b[D", keys("up", "down", "right", "left")),
        (b"\x03", keys("ctrl+c")),
        (b"\x7f\t\x1b[Z", keys("backspace", "tab", "shift+tab")),
        (b"\x1b[3~\x1b[5~\x1b[6~", keys("delete", "pageup", "pagedown")),
        (b"\x1b[1;5C", keys("right")),
        (b"\x1bx", keys("alt+x")),
        (b"hello \xc3\xa9", [Action("text", "hello \u00e9")]),
        (
            b"ab\rcd",
            [Action("text", "ab"), Action("key", "enter"), Action("text", "cd")],
        ),
        (
            b"\x1b[200~line1\nline2\x1b[201~\r",
            [Action("text", "line1\nline2"), Action("key", "enter")],
        ),
    ],
)
def test_phone_keystrokes_become_herdr_actions(data, expected):
    assert InputDecoder().feed(data) == expected


def test_partial_utf8_waits_for_the_rest_of_the_character():
    decoder = InputDecoder()
    assert decoder.feed(b"\xc3") == []
    assert decoder.feed(b"\xa9") == [Action("text", "\u00e9")]


def test_unknown_escape_sequences_are_dropped_not_typed():
    assert input_keys.decode_text("\x1b[99X") == []


def test_status_report_uses_the_osc_7501_protocol_and_skips_unknown():
    assert (
        frame.status_report("working", "Claude")
        == "\x1b]7501;state=working:app=claude\x1b\\"
    )
    assert frame.status_report("unknown", "claude") == ""
    assert frame.status_report(None, "claude") == ""


def test_screen_frame_keeps_only_the_last_rows_and_trims_trailing_blanks():
    text = "a\nb\nc\nd\n\n\n"
    rendered = frame.screen_frame(text, 2)
    assert "c" in rendered and "d" in rendered
    assert "a\x1b" not in rendered and "b\x1b" not in rendered


def test_mirror_forwards_text_and_grouped_keys_in_order():
    sent = []

    class Recorder:
        def send_keys(self, pane, names):
            sent.append(("keys", pane, names))

        def send_text(self, pane, text):
            sent.append(("text", pane, text))

    mirror.forward_actions(
        Recorder(),
        "w1:p1",
        [Action("text", "hi"), Action("key", "enter"), Action("key", "esc")],
    )
    assert sent == [("text", "w1:p1", "hi"), ("keys", "w1:p1", ["enter", "esc"])]


def test_status_file_round_trips_and_goes_stale(tmp_path):
    path = str(tmp_path / "state" / "status.json")
    status_file.write_agents(
        path,
        [
            {
                "pane_id": "w1:p1",
                "agent_status": "idle",
                "agent": "claude",
                "terminal_title": "T",
            }
        ],
    )
    assert status_file.read_agents(path)["w1:p1"]["status"] == "idle"
    assert status_file.read_agents(path, now=time.time() + 120) is None
    assert status_file.read_agents(str(tmp_path / "missing.json")) is None


def test_mirror_names_are_stable_valid_hc_names():
    name = bridge.mirror_name({"terminal_id": "term_6619287b316ac1"})
    assert name == "tui-6619287b316ac1"
    assert len(bridge.mirror_name({"terminal_id": "term_" + "A" * 80})) == 32


class Arguments:
    hc = "hc"
    herdr = "herdr"
    python = "python3"
    package_root = "/pkg"
    status_file = "/example/status.json"


def test_reconcile_starts_missing_mirrors_removes_finished_and_kills_orphans(
    monkeypatch,
):
    calls = []
    monkeypatch.setattr(bridge, "run_hc", lambda hc, arguments: calls.append(arguments))
    agents = [
        {"terminal_id": "term_aaa", "pane_id": "w1:p1", "agent": "claude"},
        {"terminal_id": "term_bbb", "pane_id": "w1:p2", "agent": "codex"},
        {"terminal_id": "term_ccc", "pane_id": "w1:p3", "agent": "claude"},
    ]
    mirrors = {
        "tui-aaa": {"state": "live"},
        "tui-bbb": {"state": "finished"},
        "tui-zzz": {"state": "live"},
    }
    bridge.reconcile(Arguments, agents, mirrors)
    started = [call[call.index("--name") + 1] for call in calls if call[0] == "run"]
    assert started == ["tui-bbb", "tui-ccc"]
    assert ["rm", "tui-bbb"] in calls
    assert ["kill", "tui-zzz"] in calls
    assert ["kill", "tui-aaa"] not in calls
    first = next(call for call in calls if call[0] == "run")
    assert first[-1] == "w1:p2"
    assert first[first.index("--status-file") + 1] == "/example/status.json"
    assert "PYTHONPATH=/pkg" in first


def test_mirror_starts_in_the_agent_working_directory():
    command = bridge.start_command(
        Arguments,
        {
            "terminal_id": "term_aaa",
            "pane_id": "w1:p1",
            "agent": "claude",
            "cwd": "/repo/x",
        },
    )
    assert command[command.index("--cwd") + 1] == "/repo/x"
    without = bridge.start_command(
        Arguments, {"terminal_id": "term_aaa", "pane_id": "w1:p1", "agent": "claude"}
    )
    assert "--cwd" not in without
