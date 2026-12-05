{
  config,
  lib,
  pkgs,
  ...
}:
let
  gibibyte = 1024 * 1024 * 1024;
  minimumFreeBytes = 187 * gibibyte;
  targetFreeBytes = minimumFreeBytes + 47 * gibibyte;
  daemonEmergencyMinimumFreeBytes = 10 * gibibyte;
  daemonEmergencyTargetFreeBytes = 20 * gibibyte;
  keptGenerations = 5;
  checkInterval = "15min";
  stateDirectory = "nix-free-space-garbage-collection";
in
{
  nix = {
    gc.automatic = false;
    settings = {
      min-free = daemonEmergencyMinimumFreeBytes;
      max-free = daemonEmergencyTargetFreeBytes;
    };
  };

  systemd.services.nix-free-space-garbage-collection = {
    description = "Keep the newest Nix generations of every profile and collect store garbage when free space runs low";
    path = [ config.nix.package ];
    serviceConfig = {
      Type = "oneshot";
      StateDirectory = stateDirectory;
      Nice = 19;
      IOSchedulingClass = "idle";
      ExecStart = lib.escapeShellArgs [
        "${pkgs.python3}/bin/python3"
        "${./scripts/free_space_garbage_collection.py}"
        "--minimum-free-bytes"
        (toString minimumFreeBytes)
        "--target-free-bytes"
        (toString targetFreeBytes)
        "--kept-generations"
        (toString keptGenerations)
        "--state-file"
        "/var/lib/${stateDirectory}/free-bytes-after-last-collection"
      ];
    };
  };

  systemd.timers.nix-free-space-garbage-collection = {
    wantedBy = [ "timers.target" ];
    timerConfig = {
      OnBootSec = "5min";
      OnUnitActiveSec = checkInterval;
    };
  };
}
