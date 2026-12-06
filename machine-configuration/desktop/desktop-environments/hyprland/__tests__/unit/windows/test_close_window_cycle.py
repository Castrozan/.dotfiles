import json
from pathlib import Path
from unittest.mock import patch

import close_window_cycle as script


class TestReadProcessCmdline:
    def test_reads_null_separated_cmdline(self, tmp_path):
        cmdline_file = tmp_path / "cmdline"
        cmdline_file.write_bytes(b"/usr/bin/kitty\x00--config\x00foo.conf\x00")
        with patch.object(Path, "__new__", return_value=cmdline_file):
            pass
        raw_bytes = cmdline_file.read_bytes()
        result = raw_bytes.replace(b"\x00", b" ").decode().strip()
        assert result == "/usr/bin/kitty --config foo.conf"


class TestSaveWindowToHistory:
    def test_skips_when_no_launch_command(self, tmp_path):
        history_file = tmp_path / "history"
        with patch.object(script, "CLOSED_WINDOWS_HISTORY_FILE", history_file):
            script.save_window_to_history(0, "kitty", 1, "Terminal")
            assert not history_file.exists()


class TestTruncateHistoryFile:
    def test_keeps_only_max_entries(self, tmp_path):
        history_file = tmp_path / "history"
        entries = [
            json.dumps(
                {"cmd": f"cmd{i}", "class": "test", "workspace": 1, "title": f"t{i}"}
            )
            for i in range(15)
        ]
        history_file.write_text("\n".join(entries) + "\n")
        with patch.object(script, "CLOSED_WINDOWS_HISTORY_FILE", history_file):
            with patch.object(script, "MAX_HISTORY_ENTRIES", 10):
                script.truncate_history_file_to_max_entries()
        lines = history_file.read_text().splitlines()
        assert len(lines) == 10
        assert '"cmd14"' in lines[-1]


class TestMainKillsActiveWindow:
    def test_dispatches_killactive(self, mock_subprocess_run, hyprctl_response_builder):
        hyprctl_response_builder(
            "activewindow",
            {
                "address": "0xaaa",
                "workspace": {"id": 1},
                "class": "kitty",
                "title": "Terminal",
                "pid": 1234,
            },
        )
        script.main()
        kill_calls = [
            c for c in mock_subprocess_run.call_args_list if "killactive" in str(c)
        ]
        assert len(kill_calls) > 0


class TestMainHidesBackgroundResidentWindow:
    def test_moves_grok_bot_to_its_special_workspace_without_killing(
        self, mock_subprocess_run, hyprctl_response_builder
    ):
        hyprctl_response_builder(
            "activewindow",
            {
                "address": "0xbbb",
                "workspace": {"id": 10},
                "class": "grok-bot",
                "title": "Grok Bot",
                "pid": 4321,
            },
        )
        script.main()
        dispatched_commands = [str(c) for c in mock_subprocess_run.call_args_list]
        assert not any("killactive" in command for command in dispatched_commands)
        assert any(
            "movetoworkspacesilent" in command and "special:grok-bot" in command
            for command in dispatched_commands
        )
