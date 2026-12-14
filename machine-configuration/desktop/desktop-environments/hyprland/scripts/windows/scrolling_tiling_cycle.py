from typing import NamedTuple

from hyprland_ipc import (
    get_active_window,
    get_focused_monitor,
    run_hyprctl_batch,
    run_hyprctl_json,
)


class TilingMode(NamedTuple):
    layout_message: str
    gap_between_windows: int


TILE_EVERY_WINDOW = TilingMode("fit all", 2)
HALVES = TilingMode("colresize all 0.5", 2)
CAROUSEL = TilingMode("colresize all 1.0", 0)

VERTICAL_SCROLL_DIRECTIONS = {"down", "up"}
SMALLEST_CAROUSEL_SHARE = 0.75
SMALLEST_HALVES_SHARE = 0.4
LARGEST_HALVES_SHARE = 0.6


def next_tiling_mode(window_share_of_monitor: float) -> TilingMode:
    if window_share_of_monitor >= SMALLEST_CAROUSEL_SHARE:
        return TILE_EVERY_WINDOW
    if SMALLEST_HALVES_SHARE <= window_share_of_monitor <= LARGEST_HALVES_SHARE:
        return CAROUSEL
    return HALVES


def scroll_axis_index() -> int:
    direction_option = run_hyprctl_json("getoption", "scrolling:direction") or {}
    if direction_option.get("str") in VERTICAL_SCROLL_DIRECTIONS:
        return 1
    return 0


def window_share_of_monitor(window: dict, monitor: dict) -> float:
    axis_index = scroll_axis_index()
    monitor_length = (monitor["width"], monitor["height"])[axis_index]
    return window["size"][axis_index] * monitor["scale"] / monitor_length


def cycle_tiling() -> None:
    active_window = get_active_window()
    focused_monitor = get_focused_monitor()
    if not active_window or not focused_monitor:
        return
    if active_window.get("floating") or "size" not in active_window:
        return

    tiling_mode = next_tiling_mode(
        window_share_of_monitor(active_window, focused_monitor)
    )
    workspace_id = active_window["workspace"]["id"]
    run_hyprctl_batch(
        f"keyword workspace {workspace_id}, gapsin:{tiling_mode.gap_between_windows}; "
        f"dispatch layoutmsg {tiling_mode.layout_message}; "
        f"dispatch focuswindow address:{active_window['address']}"
    )


def main() -> None:
    cycle_tiling()


if __name__ == "__main__":
    main()
