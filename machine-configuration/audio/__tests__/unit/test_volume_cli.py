from unittest.mock import patch

import pytest
import volume


class TestMain:
    @pytest.mark.parametrize("args", [[], ["--get"]])
    def test_get_volume(self, capsys, args):
        with (
            patch("volume.sys.argv", ["cmd", *args]),
            patch("volume.get_volume_for_active_sink", return_value=65),
        ):
            volume.main()
            assert capsys.readouterr().out.strip() == "65"

    @pytest.mark.parametrize(
        ("flag", "function", "args"),
        [
            ("--inc", "increase_volume", (5,)),
            ("--dec", "decrease_volume", (5,)),
            ("--inc-precise", "increase_volume", (1,)),
            ("--dec-precise", "decrease_volume", (1,)),
            ("--toggle", "toggle_mute", ()),
            ("--toggle-mic", "toggle_microphone_mute", ()),
        ],
    )
    def test_dispatches_action(self, flag, function, args):
        with (
            patch("volume.sys.argv", ["cmd", flag]),
            patch(f"volume.{function}") as action,
        ):
            volume.main()
            action.assert_called_once_with(*args)

    def test_get_icon(self, capsys):
        with (
            patch("volume.sys.argv", ["cmd", "--get-icon"]),
            patch(
                "volume.get_volume_icon_path",
                return_value="/path/volume-high.png",
            ),
        ):
            volume.main()
            assert "volume-high.png" in capsys.readouterr().out

    def test_get_mic_icon(self, capsys):
        with patch("volume.sys.argv", ["cmd", "--get-mic-icon"]):
            volume.main()
            assert "microphone.png" in capsys.readouterr().out
