{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
let
  hostSettingsSecret = ../../../secrets/credentials/blooddesk-host-settings.age;
  rebuildSafeLaunchAgentLibrary =
    import ../../operating-system/launchd/rebuild-safe-launch-agent-library.nix
      { inherit config lib pkgs; };
in
lib.mkIf (builtins.pathExists hostSettingsSecret) (
  lib.mkMerge [
    {
      age.secrets."credentials/blooddesk-host-settings" = {
        file = hostSettingsSecret;
        path = "${config.home.homeDirectory}/Library/Application Support/BloodDesk/config.ini";
      };
    }
    (rebuildSafeLaunchAgentLibrary.mkRebuildSafeLaunchAgent {
      name = "blooddesk";
      label = "com.dotfiles.blooddesk";
      package = import ./blooddesk-mac-package.nix { inherit inputs pkgs; };
      executableName = "blooddesk";
      restartWhenPackageChanges = true;
      applicationHoldsItsOwnPermissions = true;
      programArguments = [
        "host"
        "--fps"
        "60"
      ];
      serviceConfig = {
        KeepAlive = true;
        ProcessType = "Interactive";
        RunAtLoad = true;
        StandardOutPath = "/dev/null";
        StandardErrorPath = "/tmp/blooddesk.log";
      };
    })
  ]
)
