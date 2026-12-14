from hyprland_ipc import (
    get_active_window,
    get_focused_monitor,
    run_hyprctl,
    run_hyprctl_json,
)

TILE_EVERY_WINDOW_MESSAGE = "fit all"
HALVES_MESSAGE = "colresize all 0.5"
CAROUSEL_MESSAGE = "colresize all 1.0"

VERTICAL_SCROLL_DIRECTIONS = {"down", "up"}
SMALLEST_CAROUSEL_SHARE = 0.75
SMALLEST_HALVES_SHARE = 0.4
LARGEST_HALVES_SHARE = 0.6


def next_tiling_message(window_share_of_monitor: float) -> str:
    if window_share_of_monitor >= SMALLEST_CAROUSEL_SHARE:
        return TILE_EVERY_WINDOW_MESSAGE
    if SMALLEST_HALVES_SHARE <= window_share_of_monitor <= LARGEST_HALVES_SHARE:
        return CAROUSEL_MESSAGE
    return HALVES_MESSAGE


def scroll_axis_index() -> int:
    direction_option = run_hyprctl_json("getoption", "scrolling:direction") or {}
    if direction_option.get("str") in VERTICAL_SCROLL_DIRECTIONS:
        return 1
    return 0


def active_window_share_of_monitor() -> float | None:
    active_window = get_active_window()
    focused_monitor = get_focused_monitor()
    if not active_window or not focused_monitor:
        return None
    if active_window.get("floating") or "size" not in active_window:
        return None

    axis_index = scroll_axis_index()
    monitor_length = (focused_monitor["width"], focused_monitor["height"])[axis_index]
    return active_window["size"][axis_index] * focused_monitor["scale"] / monitor_length


def cycle_tiling() -> None:
    window_share_of_monitor = active_window_share_of_monitor()
    if window_share_of_monitor is None:
        return
    run_hyprctl("dispatch", "layoutmsg", next_tiling_message(window_share_of_monitor))


def main() -> None:
    cycle_tiling()


if __name__ == "__main__":
    main()
