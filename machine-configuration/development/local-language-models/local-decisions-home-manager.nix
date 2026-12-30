{
  config,
  lib,
  pkgs,
  inputs,
  ...
}:
let
  port = "8047";
  log = "${config.home.homeDirectory}/Library/Logs/local-decisions.log";
  rebuildSafeLaunchAgentLibrary =
    import ../../operating-system/launchd/rebuild-safe-launch-agent-library.nix
      { inherit config lib pkgs; };
in
lib.mkMerge [
  (rebuildSafeLaunchAgentLibrary.mkRebuildSafeLaunchAgent {
    name = "local-decisions";
    label = "com.dotfiles.local-decisions";
    package = inputs.agent-api.packages.${pkgs.stdenv.hostPlatform.system}.local-decisions;
    executableName = "local-decisions";
    programArguments = [
      "--launchd-socket"
      "Decisions"
    ];
    serviceConfig = {
      RunAtLoad = false;
      KeepAlive = false;
      ProcessType = "Interactive";
      Sockets.Decisions = {
        SockNodeName = "127.0.0.1";
        SockServiceName = port;
      };
      StandardOutPath = log;
      StandardErrorPath = log;
    };
  })
  {
    services.avatar.comparedDecisionsUrl = "http://127.0.0.1:${port}/v1/decisions";
  }
]
