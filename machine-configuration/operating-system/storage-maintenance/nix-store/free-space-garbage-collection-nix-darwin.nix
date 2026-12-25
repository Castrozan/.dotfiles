{
  config,
  lib,
  pkgs,
  ...
}:
let
  policy = import ./free-space-garbage-collection-policy.nix { inherit pkgs; };
  label = "nix-free-space-garbage-collection";
  logPath = "/var/log/${label}.log";
  rotatedLogKilobytes = 1024;
  keptRotatedLogs = 3;
in
{
  nix = {
    gc.automatic = false;
    settings = {
      min-free = policy.daemonEmergencyMinimumFreeBytes;
      max-free = policy.daemonEmergencyTargetFreeBytes;
    };
  };

  launchd.daemons.${label} = {
    path = [
      config.nix.package
      pkgs.lsof
    ];
    command = lib.escapeShellArgs (
      policy.collectionCommand {
        stateFile = "/var/db/${label}/free-bytes-after-last-collection";
        homeRoot = "/Users";
      }
    );
    serviceConfig = {
      RunAtLoad = true;
      StartInterval = policy.checkIntervalSeconds;
      ProcessType = "Background";
      LowPriorityIO = true;
      Nice = 19;
      StandardOutPath = logPath;
      StandardErrorPath = logPath;
    };
  };

  environment.etc."newsyslog.d/${label}.conf".text = ''
    ${logPath} 644 ${toString keptRotatedLogs} ${toString rotatedLogKilobytes} * N
  '';
}
