{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
let
  rebuildSafeLaunchAgentLib =
    import ../../../../../operating-system/launchd/rebuild-safe-launch-agent-library.nix
      {
        inherit config lib pkgs;
      };
  herdrPackage = import ../../herdr-package.nix { inherit pkgs inputs; };
  herdrClientTools = import ../../packages/herdr-client-package.nix {
    inherit pkgs herdrPackage;
  };
  herdrCore = import ../../packages/herdr-core-package.nix { inherit pkgs; };
  bridgeSources = pkgs.runCommand "herdr-core-bridge-sources" { } ''
    mkdir -p "$out"
    cp -r ${./.} "$out/herdr_core_bridge"
  '';
  statusFile = "${config.xdg.stateHome}/herdr-core-bridge/agents.json";
  bridgePath = lib.concatStringsSep ":" [
    "/etc/profiles/per-user/${config.home.username}/bin"
    "${config.home.homeDirectory}/.nix-profile/bin"
    "/run/current-system/sw/bin"
    "/nix/var/nix/profiles/default/bin"
    "/usr/bin"
    "/bin"
  ];
  bridge = pkgs.writeShellApplication {
    name = "herdr-core-bridge";
    text = ''
      export PYTHONPATH=${bridgeSources}
      exec ${pkgs.python3}/bin/python3 -m herdr_core_bridge.bridge \
        --herdr ${herdrClientTools.package}/bin/herdr \
        --rex /etc/profiles/per-user/${config.home.username}/bin/rex \
        --hc ${herdrCore}/bin/hc \
        --python ${pkgs.python3}/bin/python3 \
        --package-root ${bridgeSources} \
        --status-file ${lib.escapeShellArg statusFile}
    '';
  };
in
{
  config = lib.mkMerge [
    (lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
      systemd.user.services.herdr-core-bridge = {
        Unit = {
          Description = "Mirror Herdr TUI agents into herdr-core for the phone app";
          After = [ "herdr.service" ];
        };
        Service = {
          ExecStart = "${bridge}/bin/herdr-core-bridge";
          Environment = [
            "HOME=${config.home.homeDirectory}"
            "PATH=${bridgePath}"
          ];
          Restart = "always";
          RestartSec = 5;
        };
        Install.WantedBy = [ "default.target" ];
      };
    })

    (lib.mkIf pkgs.stdenv.hostPlatform.isDarwin (
      rebuildSafeLaunchAgentLib.mkRebuildSafeLaunchAgent {
        name = "herdr-core-bridge";
        label = "com.dotfiles.herdr-core-bridge";
        package = bridge;
        executableName = "herdr-core-bridge";
        serviceConfig = {
          EnvironmentVariables = {
            HOME = config.home.homeDirectory;
            PATH = bridgePath;
          };
          RunAtLoad = true;
          KeepAlive = true;
          StandardOutPath = "${config.home.homeDirectory}/Library/Logs/herdr-core-bridge.log";
          StandardErrorPath = "${config.home.homeDirectory}/Library/Logs/herdr-core-bridge.log";
        };
      }
    ))
  ];
}
