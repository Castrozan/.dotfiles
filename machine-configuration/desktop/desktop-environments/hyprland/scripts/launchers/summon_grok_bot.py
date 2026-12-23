import subprocess
import time

from hyprland_ipc import (
    get_active_workspace_id_via_activeworkspace,
    get_all_clients,
    run_hyprctl,
    run_hyprctl_batch,
)

GROK_BOT_CLASS = "grok-bot"
LAUNCH_WAIT_MAX_ATTEMPTS = 50
LAUNCH_WAIT_INTERVAL_SECONDS = 0.1


def find_clients_by_class(window_class: str) -> list[dict]:
    return [c for c in get_all_clients() if c.get("class") == window_class]


def find_grok_bot_window() -> dict | None:
    clients = find_clients_by_class(GROK_BOT_CLASS)
    for client in clients:
        if not client.get("floating"):
            return client
    return clients[0] if clients else None


def move_window_to_workspace_and_focus(
    window_address: str, target_workspace_id: int
) -> None:
    run_hyprctl_batch(
        f"dispatch movetoworkspace {target_workspace_id},address:{window_address}; "
        f"dispatch focuswindow address:{window_address}"
    )


def wait_for_grok_bot_window() -> dict | None:
    for _ in range(LAUNCH_WAIT_MAX_ATTEMPTS):
        client = find_grok_bot_window()
        if client is not None:
            return client
        time.sleep(LAUNCH_WAIT_INTERVAL_SECONDS)
    return None


def launch_and_summon_grok_bot(target_workspace_id: int) -> None:
    subprocess.Popen(["grok-bot"])
    client = wait_for_grok_bot_window()
    if client is None:
        return
    if client.get("workspace", {}).get("id") != target_workspace_id:
        move_window_to_workspace_and_focus(client["address"], target_workspace_id)
    else:
        run_hyprctl("dispatch", "focuswindow", f"address:{client['address']}")


def summon_or_launch_grok_bot() -> None:
    current_workspace_id = get_active_workspace_id_via_activeworkspace()
    client = find_grok_bot_window()

    if client is None:
        launch_and_summon_grok_bot(current_workspace_id)
        return

    window_address = client["address"]
    window_workspace_id = client.get("workspace", {}).get("id")

    if window_workspace_id == current_workspace_id:
        run_hyprctl("dispatch", "focuswindow", f"address:{window_address}")
        return

    move_window_to_workspace_and_focus(window_address, current_workspace_id)


def main() -> None:
    summon_or_launch_grok_bot()


if __name__ == "__main__":
    main()
