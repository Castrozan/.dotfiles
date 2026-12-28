{
  config,
  lib,
  pkgs,
  ...
}:
let
  policy = import ./free-space-garbage-collection-policy.nix { inherit pkgs; };
  stateDirectory = "nix-free-space-garbage-collection";
in
{
  nix = {
    gc.automatic = false;
    settings = {
      keep-outputs = true;
      min-free = policy.daemonEmergencyMinimumFreeBytes;
      max-free = policy.daemonEmergencyTargetFreeBytes;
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
      ExecStart = lib.escapeShellArgs (
        policy.collectionCommand {
          stateFile = "/var/lib/${stateDirectory}/free-bytes-after-last-collection";
          homeRoot = "/home";
        }
      );
    };
  };

  systemd.timers.nix-free-space-garbage-collection = {
    wantedBy = [ "timers.target" ];
    timerConfig = {
      OnBootSec = "5min";
      OnUnitActiveSec = "${toString policy.checkIntervalSeconds}s";
    };
  };
}
