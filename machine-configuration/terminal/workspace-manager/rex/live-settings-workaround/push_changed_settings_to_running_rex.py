import json
import plistlib
import sys
from pathlib import Path

from open_rex_window_on_focused_session import (
    REX_PREFERENCES_DOMAIN,
    local_application_client_id,
    run_command,
    run_rex,
)


TAB_STYLE_KEY = "Workspace.tabStyle"
SIDEBAR_POSITION_KEY = "Workspace.sidebarPosition"
TOOLBAR_LAYOUT_ACTION = "interface.toolbar.layout"

ACTION_BY_PREFERENCE = {
    TAB_STYLE_KEY: TOOLBAR_LAYOUT_ACTION,
    SIDEBAR_POSITION_KEY: TOOLBAR_LAYOUT_ACTION,
    "Workspace.appIcon": "interface.app_icon.selection",
    "Workspace.appIconVisibility": "interface.app_icon.show_app_icon",
    "Workspace.appearance": "interface.appearance.scheme",
    "Workspace.darkThemeID": "themes.dark.palette",
    "Workspace.darkUsesExtendedThemePalette": "themes.dark.extended_palette",
    "Workspace.experiments.terminalGridAnchor": "developer.experimental.terminal_anchor",
    "Workspace.interfaceStyle": "interface.appearance.style",
    "Workspace.lightThemeID": "themes.light.palette",
    "Workspace.playsProgramActivitySounds": "notifications.activity.sounds",
    "Workspace.shellIconTheme": "interface.tabs.shell_icon_theme",
    "Workspace.showsProgramActivityNotifications": "notifications.activity.system_notifications",
    "Workspace.sshAgentChoice": "remote_hosts.ssh.agent",
    "Workspace.tabIconColorMode": "interface.tabs.color",
    "Workspace.tabIconCount": "interface.tabs.count",
    "Workspace.tabsFillAvailableSpace": "interface.tab_behavior.fill",
    "Workspace.terminalCopyOnSelect": "terminal.selection.copy_on_select",
    "Workspace.terminalCustomSchemeLinks": "terminal.links.custom_schemes",
    "Workspace.terminalFontPointSize": "terminal.typography.size",
    "Workspace.terminalSmoothScrolling": "terminal.scrolling.smooth",
    "Workspace.toolbarBehavior": "interface.toolbar.auto_hide_toolbar",
    "rex.developer-mode-enabled": "developer.mode.enabled",
}

ACTION_VALUE_BY_PREFERENCE_VALUE = {
    "Workspace.appIconVisibility": {"dockAndMenuBar": "dock_and_menu_bar"},
    "Workspace.interfaceStyle": {"modern": "glass", "system": "classic"},
    "Workspace.shellIconTheme": {"themed": "theme", "themedAlt": "theme_accent"},
    "Workspace.tabIconColorMode": {
        "activePanes": "active_panes",
        "activeTabs": "active_tabs",
    },
    "Workspace.terminalCustomSchemeLinks": {"open": "always", "block": "never"},
    "Workspace.toolbarBehavior": {
        "alwaysShow": "always_show",
        "onHover": "on_hover",
    },
}


def stored_preferences():
    exported = run_command(
        ["/usr/bin/defaults", "export", REX_PREFERENCES_DOMAIN, "-"], text=False
    )
    return plistlib.loads(exported.stdout) if exported.returncode == 0 else {}


def settings_differing_from_stored(declared_settings):
    stored = stored_preferences()
    return [key for key, value in declared_settings.items() if stored.get(key) != value]


def action_value(key, declared_settings):
    if ACTION_BY_PREFERENCE[key] == TOOLBAR_LAYOUT_ACTION:
        if declared_settings.get(TAB_STYLE_KEY) == "horizontal":
            return "above"
        return declared_settings.get(SIDEBAR_POSITION_KEY, "left")
    value = declared_settings[key]
    return ACTION_VALUE_BY_PREFERENCE_VALUE.get(key, {}).get(value, value)


def push_setting(rex, client_id, key, declared_settings):
    arguments = json.dumps({"value": action_value(key, declared_settings)})
    action = f"client.setting.{ACTION_BY_PREFERENCE[key]}"
    run_rex(rex, "-C", client_id, "do", action, "--args", arguments)


def push_changed_settings(rex, declared_settings):
    changed_settings = settings_differing_from_stored(declared_settings)
    if not changed_settings:
        return []
    client_id = local_application_client_id(rex)
    if client_id is None:
        return []
    for key in changed_settings:
        if key in ACTION_BY_PREFERENCE:
            push_setting(rex, client_id, key, declared_settings)
    return settings_differing_from_stored(declared_settings)


if __name__ == "__main__":
    settings_needing_restart = push_changed_settings(
        sys.argv[1], json.loads(Path(sys.argv[2]).read_text())
    )
    if settings_needing_restart:
        print(
            "Restart Rex to apply: " + ", ".join(settings_needing_restart),
            file=sys.stderr,
        )
