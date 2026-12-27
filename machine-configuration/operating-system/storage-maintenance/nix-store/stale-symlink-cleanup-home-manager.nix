{
  config,
  lib,
  pkgs,
  ...
}:

let
  homeDir = config.home.homeDirectory;
  configurationDirectory = "${homeDir}/.config";
  scanSecondsPerDirectory = 20;

  directoriesToScan = [
    configurationDirectory
    "${homeDir}/.claude"
    "${homeDir}/.local"
    "${homeDir}/.codex"
  ];

  removeStaleNixStoreSymlinks = pkgs.writeShellApplication {
    name = "remove-stale-nix-store-symlinks";
    runtimeInputs = [
      pkgs.coreutils
      pkgs.findutils
      pkgs.gnused
    ];
    text = ''
      exec ${pkgs.bash}/bin/bash -euo pipefail ${pkgs.liveCheckoutPath ./scripts/remove-stale-nix-store-symlinks.sh} "$@"
    '';
  };
in
{
  systemd.user.services.stale-nix-store-symlink-cleanup = {
    Unit.Description = "Remove dangling nix store symlinks from the home directory";
    Service = {
      Type = "oneshot";
      Nice = 19;
      IOSchedulingClass = "idle";
      ExecStart = "${removeStaleNixStoreSymlinks}/bin/remove-stale-nix-store-symlinks ${toString scanSecondsPerDirectory} ${
        lib.escapeShellArgs ([ configurationDirectory ] ++ directoriesToScan)
      }";
    };
  };

  systemd.user.timers.stale-nix-store-symlink-cleanup = {
    Unit.Description = "Remove dangling nix store symlinks daily";
    Timer = {
      OnCalendar = "daily";
      Persistent = true;
    };
    Install.WantedBy = [ "timers.target" ];
  };
}
