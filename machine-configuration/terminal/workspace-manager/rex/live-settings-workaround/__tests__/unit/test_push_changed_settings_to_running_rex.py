import importlib.util
import json
import sys
from pathlib import Path

import pytest

WORKAROUND_DIRECTORY = Path(__file__).parents[2]
STORED_VALUE_BY_ACTION_VALUE = {
    ("client.setting.interface.toolbar.layout", "above"): (
        "Workspace.tabStyle",
        "horizontal",
    ),
    ("client.setting.interface.tabs.color", "active_tabs"): (
        "Workspace.tabIconColorMode",
        "activeTabs",
    ),
}


class RunningRex:
    def __init__(self, preferences):
        self.preferences = preferences
        self.performed = []

    def run(self, rex, *arguments):
        action = arguments[3]
        value = json.loads(arguments[5])["value"]
        self.performed.append((action, value))
        stored = STORED_VALUE_BY_ACTION_VALUE.get((action, value))
        if stored:
            self.preferences[stored[0]] = stored[1]


@pytest.fixture
def settings_pusher(monkeypatch):
    monkeypatch.syspath_prepend(str(WORKAROUND_DIRECTORY.parent / "scripts"))
    specification = importlib.util.spec_from_file_location(
        "push_changed_settings_to_running_rex",
        WORKAROUND_DIRECTORY / "push_changed_settings_to_running_rex.py",
    )
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    yield module
    sys.modules.pop("open_rex_window_on_focused_session", None)


def push(settings_pusher, monkeypatch, stored, declared, client_id="client:local"):
    running_rex = RunningRex(dict(stored))
    monkeypatch.setattr(settings_pusher, "run_rex", running_rex.run)
    monkeypatch.setattr(
        settings_pusher, "stored_preferences", lambda: running_rex.preferences
    )
    monkeypatch.setattr(
        settings_pusher, "local_application_client_id", lambda rex: client_id
    )
    needing_restart = settings_pusher.push_changed_settings("rex", declared)
    return running_rex.performed, needing_restart


def test_only_changed_settings_reach_the_running_application(
    settings_pusher, monkeypatch
):
    performed, needing_restart = push(
        settings_pusher,
        monkeypatch,
        stored={
            "Workspace.tabStyle": "vertical",
            "Workspace.tabIconColorMode": "always",
            "Workspace.tabIconCount": 5,
        },
        declared={
            "Workspace.tabStyle": "horizontal",
            "Workspace.tabIconColorMode": "activeTabs",
            "Workspace.tabIconCount": 5,
        },
    )

    assert performed == [
        ("client.setting.interface.toolbar.layout", "above"),
        ("client.setting.interface.tabs.color", "active_tabs"),
    ]
    assert needing_restart == []


def test_settings_the_application_did_not_take_need_a_restart(
    settings_pusher, monkeypatch
):
    performed, needing_restart = push(
        settings_pusher,
        monkeypatch,
        stored={},
        declared={
            "Workspace.windowBlurPercent": 10.0,
            "Workspace.darkThemeID": "refused-theme",
        },
    )

    assert performed == [("client.setting.themes.dark.palette", "refused-theme")]
    assert needing_restart == ["Workspace.windowBlurPercent", "Workspace.darkThemeID"]


def test_a_closed_application_needs_no_restart(settings_pusher, monkeypatch):
    performed, needing_restart = push(
        settings_pusher,
        monkeypatch,
        stored={},
        declared={"Workspace.tabStyle": "horizontal"},
        client_id=None,
    )

    assert performed == []
    assert needing_restart == []
