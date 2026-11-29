{
  helpers,
  lib,
  ...
}:
let
  inherit (helpers) mkEvalCheck;

  cfg = helpers.homeManagerTestConfiguration [ ../fuzzel-home-manager.nix ];

  vicinaeToggleChord = import ../vicinae-toggle-chord.nix;
  vicinaeModules = [
    ../../../../operating-system/health-check/health-check-home-manager.nix
    ../vicinae-home-manager.nix
  ];
  vicinaeConfiguration = helpers.homeManagerTestConfigurationForDarwin vicinaeModules;
  linuxConfiguration = helpers.homeManagerTestConfiguration vicinaeModules;
  vicinaeGeneratedSettings =
    builtins.fromJSON
      vicinaeConfiguration.home.file.".config/vicinae/nix-generated-settings.json".text;
  vicinaeLaunchConfiguration = vicinaeConfiguration.launchd.agents.vicinae.config;
  launcherKarabinerRule = builtins.head (
    import ../../../input/karabiner/rules/window-management-rules.nix { }
  );
in
{
  domain-desktop-fuzzel-enabled =
    mkEvalCheck "domain-desktop-fuzzel-enabled" cfg.programs.fuzzel.enable
      "fuzzel launcher should be enabled";

  domain-desktop-vicinae-telemetry-disabled =
    mkEvalCheck "domain-desktop-vicinae-telemetry-disabled"
      (vicinaeGeneratedSettings.telemetry.system_info == false)
      "Vicinae system telemetry defaults to on and must be disabled by the generated settings";

  domain-desktop-vicinae-chrome-alias = mkEvalCheck "domain-desktop-vicinae-chrome-alias" (
    vicinaeGeneratedSettings.providers.scripts.entrypoints."generated-application.com.google.Chrome.sh".alias
    == "gc"
  ) "gc falls below Vicinae's match floor for Google Chrome, so the alias must recover it";

  domain-desktop-vicinae-native-application-list-disabled =
    mkEvalCheck "domain-desktop-vicinae-native-application-list-disabled"
      (vicinaeGeneratedSettings.providers.applications.enabled == false)
      "Native application rows only focus running apps and would duplicate the generated new-instance rows";

  domain-desktop-vicinae-application-launch-shows-no-badge =
    mkEvalCheck "domain-desktop-vicinae-application-launch-shows-no-badge"
      (vicinaeLaunchConfiguration.EnvironmentVariables.VICINAE_DISABLE_HUD == "1")
      "Silent scripts flash a Script executed badge on every application launch unless the badge is disabled";

  domain-desktop-vicinae-application-scripts-follow-installed-applications =
    mkEvalCheck "domain-desktop-vicinae-application-scripts-follow-installed-applications"
      (
        vicinaeConfiguration.launchd.agents.vicinae-application-scripts.config.RunAtLoad == true
        && builtins.elem "/Applications" vicinaeConfiguration.launchd.agents.vicinae-application-scripts.config.WatchPaths
      )
      "Application scripts must regenerate at login and whenever installed applications change";

  domain-desktop-vicinae-karabiner-sends-registered-chord =
    mkEvalCheck "domain-desktop-vicinae-karabiner-sends-registered-chord"
      (
        vicinaeGeneratedSettings.global_shortcuts.toggle == vicinaeToggleChord.vicinaeShortcut
        && (builtins.head launcherKarabinerRule.manipulators).to == [ vicinaeToggleChord.karabinerOutput ]
      )
      "Cmd+Q must send the same chord Vicinae registers as its toggle shortcut";

  domain-desktop-vicinae-login-item-registration-suppressed =
    mkEvalCheck "domain-desktop-vicinae-login-item-registration-suppressed"
      (builtins.hasAttr ".local/state/vicinae/login-item-registered" vicinaeConfiguration.home.file)
      "Vicinae's own login item would race the launchd agent, and the loser exits and respawns forever under KeepAlive";

  domain-desktop-vicinae-launch-agent-keeps-cask-binary-alive =
    mkEvalCheck "domain-desktop-vicinae-launch-agent-keeps-cask-binary-alive"
      (
        vicinaeLaunchConfiguration.ProgramArguments == [
          "/Applications/Vicinae.app/Contents/MacOS/Vicinae"
        ]
        && vicinaeLaunchConfiguration.KeepAlive == true
      )
      "The launch agent must keep the Homebrew cask's bundle executable running";

  domain-desktop-darwin-applications-link-without-app-management =
    mkEvalCheck "domain-desktop-darwin-applications-link-without-app-management"
      (
        vicinaeConfiguration.targets.darwin.linkApps.enable
        && !vicinaeConfiguration.targets.darwin.copyApps.enable
        && vicinaeConfiguration.targets.darwin.linkApps.directory == "Applications/Home Manager Apps"
        && lib.hasSuffix "-home-manager-applications/Applications" (
          toString vicinaeConfiguration.home.file."Applications/Home Manager Apps".source
        )
        && !(vicinaeConfiguration.home.activation ? checkAppManagementPermission)
        && !(vicinaeConfiguration.home.activation ? copyApps)
      )
      "Darwin rebuilds must link the managed application directory instead of modifying app bundles or resetting App Management permissions";

  domain-desktop-darwin-application-links-leave-linux-unchanged =
    mkEvalCheck "domain-desktop-darwin-application-links-leave-linux-unchanged"
      (
        !linuxConfiguration.targets.darwin.linkApps.enable
        && !linuxConfiguration.targets.darwin.copyApps.enable
        && !(linuxConfiguration.home.file ? "Applications/Home Manager Apps")
      )
      "Darwin application linking must not create macOS application paths on Linux";
}
