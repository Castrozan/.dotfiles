{
  config,
  lib,
  pkgs,
  ...
}:
let
  privateDiskImagePinPath = ../../../../private-configuration/terminal/workspace-manager/rex/rex-disk-image.nix;
  rexBundledCommandLine = "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex";
  rexApplicationInstaller = ./scripts/ensure_rex_application.py;
in
lib.mkIf (builtins.pathExists privateDiskImagePinPath) (
  let
    diskImagePin = import privateDiskImagePinPath;
    rexDiskImage = pkgs.fetchurl { inherit (diskImagePin) url sha256; };
  in
  {
    services.openssh.extraConfig = ''
      SetEnv REX_AUTOSTART=false
    '';

    system.defaults.CustomUserPreferences."com.superlogical.rex" = {
      "Workspace.terminalFontPointSize" = 18.0;
      "rex.developer-mode-enabled" = true;
      "Workspace.experiments.isAdvancedAppearanceEnabled" = true;
      "Workspace.usesAdvancedCustomization" = true;
      "Workspace.windowTransparencyPercent" = 30.0;
      "Workspace.windowBlurPercent" = 0.0;
      "Workspace.usesPaneGlass" = true;
      "Workspace.interfaceStyle" = "modern";
      "Workspace.usesInactiveWindowStyles" = false;
      "Workspace.playsProgramActivitySounds" = false;
      "Workspace.showsProgramActivityNotifications" = false;
      "rex.client.remoteControl" = true;
      "Workspace.appearance" = "dark";
      "Workspace.darkThemeID" = "merino-dark";
      "Workspace.darkUsesExtendedThemePalette" = true;
      "Workspace.lightThemeID" = "silver-point-light";
      "Workspace.experiments.terminalGridAnchor" = "top";
      "Workspace.inactivePaneFadeMode" = "both";
      "Workspace.usesStandardInactiveWindowPaneStyles" = true;
      "Workspace.tabStyle" = "horizontal";
      "Workspace.tabBarEdge" = "top";
      "Workspace.tabsFillAvailableSpace" = true;
      "Workspace.tabIconCount" = 5;
      "Workspace.tabIconColorMode" = "always";
      "Workspace.tabIconTintMode" = "off";
      "Workspace.shellIconTheme" = "themed";
      "Workspace.toolbarBehavior" = "alwaysShow";
      "Workspace.sidebarPosition" = "left";
      "Workspace.sidebarShowsActivity" = false;
      "Workspace.activityGrouping" = "priority";
      "Workspace.appIcon" = "default";
      "Workspace.appIconVisibility" = "dockAndMenuBar";
      "Workspace.sshAgentChoice" = "system";
      "Workspace.terminalCopyOnSelect" = true;
      "Workspace.terminalCustomSchemeLinks" = "open";
      "Workspace.terminalSmoothScrolling" = true;
      "rex.agents.names-sessions" = true;
      "rex.server.automatic-restart-enabled" = true;
      "rex.server.block-plugin-reload-enabled" = false;
    };

    system.activationScripts.postActivation.text = ''
      ${pkgs.python312}/bin/python3 ${rexApplicationInstaller} ${diskImagePin.build} ${rexDiskImage} ${config.system.primaryUser} || exit 1
      sudo --user=${lib.escapeShellArg config.system.primaryUser} --set-home -- "${rexBundledCommandLine}" --autostart=false skill setup \
        --agent claude --agent codex --agent opencode --agent pi \
        || echo "warning: Rex could not install its own agent skill and startup hook" >&2
    '';
  }
)
