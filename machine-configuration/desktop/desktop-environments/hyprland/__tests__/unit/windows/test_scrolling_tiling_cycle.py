from unittest.mock import patch

import pytest

import scrolling_tiling_cycle as script


SHARE_AFTER_MODE = {
    script.CAROUSEL: lambda window_count: 1.0,
    script.HALVES: lambda window_count: 0.5,
    script.TILE_EVERY_WINDOW: lambda window_count: 1 / window_count,
}

FULL_HD_MONITOR = {"width": 1920, "height": 1080, "scale": 1.0}


@pytest.mark.parametrize("window_count", range(3, 9))
def test_cycle_visits_every_mode_and_returns_to_the_carousel(window_count):
    window_share_of_monitor = 1.0
    visited_modes = []
    for _ in range(3):
        tiling_mode = script.next_tiling_mode(window_share_of_monitor)
        visited_modes.append(tiling_mode)
        window_share_of_monitor = SHARE_AFTER_MODE[tiling_mode](window_count)

    assert visited_modes == [
        script.TILE_EVERY_WINDOW,
        script.HALVES,
        script.CAROUSEL,
    ]


def test_two_windows_alternate_between_tiled_and_carousel():
    assert script.next_tiling_mode(1.0) == script.TILE_EVERY_WINDOW
    assert script.next_tiling_mode(0.5) == script.CAROUSEL


def test_only_the_carousel_has_no_gap_between_windows():
    assert script.CAROUSEL.gap_between_windows == 0
    assert script.TILE_EVERY_WINDOW.gap_between_windows > 0
    assert script.HALVES.gap_between_windows > 0


def test_half_height_window_returns_to_a_gapless_carousel_keeping_its_focus():
    with (
        patch.object(
            script,
            "get_active_window",
            return_value={
                "address": "0xabc",
                "size": [1916, 534],
                "workspace": {"id": 11},
            },
        ),
        patch.object(script, "get_focused_monitor", return_value=FULL_HD_MONITOR),
        patch.object(script, "run_hyprctl_json", return_value={"str": "down"}),
        patch.object(script, "run_hyprctl_batch") as run_hyprctl_batch,
    ):
        script.cycle_tiling()

    run_hyprctl_batch.assert_called_once_with(
        "keyword workspace 11, gapsin:0; "
        "dispatch layoutmsg colresize all 1.0; "
        "dispatch focuswindow address:0xabc"
    )


def test_floating_window_leaves_the_layout_alone():
    with (
        patch.object(
            script,
            "get_active_window",
            return_value={"size": [800, 600], "floating": True},
        ),
        patch.object(script, "get_focused_monitor", return_value=FULL_HD_MONITOR),
        patch.object(script, "run_hyprctl_batch") as run_hyprctl_batch,
    ):
        script.cycle_tiling()

    run_hyprctl_batch.assert_not_called()
