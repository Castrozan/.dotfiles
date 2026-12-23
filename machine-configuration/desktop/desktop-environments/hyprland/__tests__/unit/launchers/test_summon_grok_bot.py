from unittest.mock import MagicMock

import summon_grok_bot as summoner


class TestSummonOrLaunchGrokBot:
    def test_focuses_window_when_already_on_active_workspace(
        self, mock_subprocess_run, hyprctl_response_builder
    ):
        hyprctl_response_builder("activeworkspace", {"id": 2})
        hyprctl_response_builder(
            "clients",
            [
                {
                    "class": "grok-bot",
                    "address": "0x123",
                    "floating": False,
                    "workspace": {"id": 2},
                }
            ],
        )

        summoner.summon_or_launch_grok_bot()

        calls = [str(c) for c in mock_subprocess_run.call_args_list]
        assert any("focuswindow" in c and "address:0x123" in c for c in calls)
        assert not any("movetoworkspace" in c for c in calls)

    def test_moves_window_from_another_workspace_to_active_workspace(
        self, mock_subprocess_run, hyprctl_response_builder
    ):
        hyprctl_response_builder("activeworkspace", {"id": 3})
        hyprctl_response_builder(
            "clients",
            [
                {
                    "class": "grok-bot",
                    "address": "0xabc",
                    "floating": False,
                    "workspace": {"id": 1},
                }
            ],
        )

        summoner.summon_or_launch_grok_bot()

        calls = [str(c) for c in mock_subprocess_run.call_args_list]
        assert any(
            "movetoworkspace 3,address:0xabc" in c
            and "focuswindow address:0xabc" in c
            for c in calls
        )

    def test_moves_window_from_special_workspace_to_active_workspace(
        self, mock_subprocess_run, hyprctl_response_builder
    ):
        hyprctl_response_builder("activeworkspace", {"id": 4})
        hyprctl_response_builder(
            "clients",
            [
                {
                    "class": "grok-bot",
                    "address": "0xdef",
                    "floating": False,
                    "workspace": {"id": -98, "name": "special:grok-bot"},
                }
            ],
        )

        summoner.summon_or_launch_grok_bot()

        calls = [str(c) for c in mock_subprocess_run.call_args_list]
        assert any(
            "movetoworkspace 4,address:0xdef" in c
            and "focuswindow address:0xdef" in c
            for c in calls
        )

    def test_launches_and_moves_newly_created_window_to_active_workspace(
        self, monkeypatch, mock_subprocess_run, hyprctl_response_builder
    ):
        popen_mock = MagicMock()
        monkeypatch.setattr(summoner.subprocess, "Popen", popen_mock)
        monkeypatch.setattr(summoner.time, "sleep", lambda _: None)

        client_responses = iter(
            [
                [],
                [
                    {
                        "class": "grok-bot",
                        "address": "0x999",
                        "floating": False,
                        "workspace": {"id": -98, "name": "special:grok-bot"},
                    }
                ],
            ]
        )
        monkeypatch.setattr(summoner, "get_all_clients", lambda: next(client_responses))
        hyprctl_response_builder("activeworkspace", {"id": 5})

        summoner.summon_or_launch_grok_bot()

        popen_mock.assert_called_once_with(["grok-bot"])
        calls = [str(c) for c in mock_subprocess_run.call_args_list]
        assert any(
            "movetoworkspace 5,address:0x999" in c
            and "focuswindow address:0x999" in c
            for c in calls
        )

    def test_prefers_non_floating_window(self, monkeypatch):
        monkeypatch.setattr(
            summoner,
            "get_all_clients",
            lambda: [
                {"class": "grok-bot", "address": "0xfloat", "floating": True},
                {"class": "grok-bot", "address": "0xmain", "floating": False},
            ],
        )

        client = summoner.find_grok_bot_window()
        assert client is not None
        assert client["address"] == "0xmain"
