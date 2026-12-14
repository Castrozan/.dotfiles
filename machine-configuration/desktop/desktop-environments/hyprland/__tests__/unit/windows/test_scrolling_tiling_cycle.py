from unittest.mock import patch

import pytest

import scrolling_tiling_cycle as script


SHARE_AFTER_MESSAGE = {
    script.CAROUSEL_MESSAGE: lambda window_count: 1.0,
    script.HALVES_MESSAGE: lambda window_count: 0.5,
    script.TILE_EVERY_WINDOW_MESSAGE: lambda window_count: 1 / window_count,
}


@pytest.mark.parametrize("window_count", range(3, 9))
def test_cycle_visits_every_mode_and_returns_to_the_carousel(window_count):
    window_share_of_monitor = 1.0
    visited_messages = []
    for _ in range(3):
        message = script.next_tiling_message(window_share_of_monitor)
        visited_messages.append(message)
        window_share_of_monitor = SHARE_AFTER_MESSAGE[message](window_count)

    assert visited_messages == [
        script.TILE_EVERY_WINDOW_MESSAGE,
        script.HALVES_MESSAGE,
        script.CAROUSEL_MESSAGE,
    ]


def test_two_windows_alternate_between_tiled_and_carousel():
    assert script.next_tiling_message(1.0) == script.TILE_EVERY_WINDOW_MESSAGE
    assert script.next_tiling_message(0.5) == script.CAROUSEL_MESSAGE


def test_share_is_measured_along_the_scrolling_direction():
    with (
        patch.object(script, "get_active_window", return_value={"size": [1916, 536]}),
        patch.object(
            script,
            "get_focused_monitor",
            return_value={"width": 1920, "height": 1080, "scale": 1.0},
        ),
        patch.object(script, "run_hyprctl_json", return_value={"str": "down"}),
        patch.object(script, "run_hyprctl") as run_hyprctl,
    ):
        script.cycle_tiling()

    run_hyprctl.assert_called_once_with(
        "dispatch", "layoutmsg", script.CAROUSEL_MESSAGE
    )


def test_floating_window_leaves_the_layout_alone():
    with (
        patch.object(
            script,
            "get_active_window",
            return_value={"size": [800, 600], "floating": True},
        ),
        patch.object(
            script,
            "get_focused_monitor",
            return_value={"width": 1920, "height": 1080, "scale": 1.0},
        ),
        patch.object(script, "run_hyprctl") as run_hyprctl,
    ):
        script.cycle_tiling()

    run_hyprctl.assert_not_called()
