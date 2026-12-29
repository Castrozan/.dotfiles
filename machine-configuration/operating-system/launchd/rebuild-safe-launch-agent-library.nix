{
  config,
  lib,
  pkgs,
}:
let
  systemLaunchctlDirectory = "/bin";
  preserveRunningLaunchAgent = pkgs.writeShellApplication {
    name = "preserve-running-launch-agent";
    runtimeInputs = [
      pkgs.coreutils
      pkgs.diffutils
      pkgs.gnugrep
      pkgs.nix
    ];
    text = ''
      exec ${pkgs.bash}/bin/bash -euo pipefail ${pkgs.liveCheckoutPath ./scripts/preserve-running-launch-agent.sh} "$@"
    '';
  };
  restartLaunchAgentOnNewPackage = pkgs.writeShellApplication {
    name = "restart-launch-agent-on-new-package";
    runtimeInputs = [ pkgs.coreutils ];
    text = ''
      exec ${pkgs.bash}/bin/bash -euo pipefail ${pkgs.liveCheckoutPath ./scripts/restart-launch-agent-on-new-package.sh} "$@"
    '';
  };
in
{
  mkRebuildSafeLaunchAgent =
    {
      name,
      label,
      package,
      executableName,
      programArguments ? [ ],
      serviceConfig,
      restartWhenPackageChanges ? false,
      applicationHoldsItsOwnPermissions ? false,
    }:
    assert lib.assertMsg (
      !(serviceConfig ? Label) && !(serviceConfig ? Program) && !(serviceConfig ? ProgramArguments)
    ) "mkRebuildSafeLaunchAgent owns Label, Program, and ProgramArguments";
    let
      launcherName = "${name}-rebuild-safe-launcher";
      packageStoreDirectoryName = builtins.baseNameOf (toString package);
      runtimeRootDirectory = "${config.xdg.stateHome}/rebuild-safe-launch-agents/${name}";
      launcherInputs = [
        pkgs.coreutils
        pkgs.findutils
        pkgs.nix
      ];
      launcherText = ''
        runtime_root_directory=${lib.escapeShellArg runtimeRootDirectory}
        runtime_root_path="$runtime_root_directory/${packageStoreDirectoryName}"
        mkdir -p "$runtime_root_directory"
        nix-store --realise ${lib.escapeShellArg (toString package)} --add-root "$runtime_root_path" --indirect >/dev/null
        find "$runtime_root_directory" -type l ! -name ${lib.escapeShellArg packageStoreDirectoryName} -delete
        exec ${lib.escapeShellArgs ([ "${package}/bin/${executableName}" ] ++ programArguments)} "$@"
      '';
      launcher =
        if applicationHoldsItsOwnPermissions then
          pkgs.writeTextFile {
            name = launcherName;
            executable = true;
            destination = "/bin/${launcherName}";
            text = ''
              #!/bin/bash
              set -euo pipefail
              export PATH="${lib.makeBinPath launcherInputs}:$PATH"
              ${launcherText}'';
          }
        else
          pkgs.writeShellApplication {
            name = launcherName;
            runtimeInputs = launcherInputs;
            text = launcherText;
          };
      stableLauncherPath = "${config.home.profileDirectory}/bin/${launcherName}";
    in
    {
      home = {
        packages = [ launcher ];
        activation."preserveRunningLaunchAgent-${name}" =
          lib.hm.dag.entryBetween [ "setupLaunchAgents" ] [ "writeBoundary" ]
            ''
              PATH="$PATH:${systemLaunchctlDirectory}" run ${preserveRunningLaunchAgent}/bin/preserve-running-launch-agent \
                ${lib.escapeShellArg label} \
                "$newGenPath/LaunchAgents/${label}.plist" \
                ${lib.escapeShellArg "${config.home.homeDirectory}/Library/LaunchAgents/${label}.plist"} \
                ${lib.escapeShellArg runtimeRootDirectory}
            '';
        activation."restartLaunchAgentOnNewPackage-${name}" = lib.mkIf restartWhenPackageChanges (
          lib.hm.dag.entryAfter [ "setupLaunchAgents" ] ''
            PATH="$PATH:${systemLaunchctlDirectory}" run ${restartLaunchAgentOnNewPackage}/bin/restart-launch-agent-on-new-package \
              ${lib.escapeShellArg label} \
              ${lib.escapeShellArg "${runtimeRootDirectory}/${packageStoreDirectoryName}"} \
              ${lib.escapeShellArg "${config.home.homeDirectory}/Library/LaunchAgents/${label}.plist"}
          ''
        );
      };

      launchd.agents.${name} = {
        enable = true;
        config = serviceConfig // {
          Label = label;
          ProgramArguments = [ stableLauncherPath ];
        };
      };
    };
}
