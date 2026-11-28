{
  pkgs,
  lib,
  inputs,
  ...
}:
let
  watchdogInvocationIntervalSeconds = 15;

  watchdogPythonEnvironment = pkgs.python312.withPackages (pythonPackages: [
    pythonPackages.psutil
  ]);

  watchdogScriptSource = import "${inputs.chrome-devtools-toolkit}/watchdog-source.nix" {
    inherit pkgs;
  };

  watchdogProgramArguments = [
    "${watchdogPythonEnvironment}/bin/python"
    "${watchdogScriptSource}/chrome_devtools_mcp_watchdog.py"
  ];

  watchdogLogFilePath = "/tmp/chrome-devtools-mcp-runaway-watchdog.log";

  chromeDevtoolsMcpRunawayWatchdogEnabled = false;
in
{
  config = lib.mkMerge [
    (lib.mkIf (chromeDevtoolsMcpRunawayWatchdogEnabled && pkgs.stdenv.hostPlatform.isDarwin) {
      launchd.agents.chrome-devtools-mcp-runaway-watchdog = {
        enable = true;
        config = {
          Label = "com.dotfiles.chrome-devtools-mcp-runaway-watchdog";
          ProgramArguments = watchdogProgramArguments;
          RunAtLoad = true;
          StartInterval = watchdogInvocationIntervalSeconds;
          StandardOutPath = watchdogLogFilePath;
          StandardErrorPath = watchdogLogFilePath;
        };
      };
    })
    (lib.mkIf (chromeDevtoolsMcpRunawayWatchdogEnabled && pkgs.stdenv.hostPlatform.isLinux) {
      systemd.user.services.chrome-devtools-mcp-runaway-watchdog = {
        Unit.Description = "Reap orphaned and CPU-runaway chrome-devtools-mcp instances";
        Service = {
          Type = "oneshot";
          ExecStart = lib.concatStringsSep " " watchdogProgramArguments;
        };
      };
      systemd.user.timers.chrome-devtools-mcp-runaway-watchdog = {
        Unit.Description = "Periodic chrome-devtools-mcp watchdog (orphan + CPU-runaway reaping)";
        Timer = {
          OnBootSec = "1min";
          OnUnitActiveSec = "${toString watchdogInvocationIntervalSeconds}s";
          Persistent = true;
        };
        Install.WantedBy = [ "timers.target" ];
      };
    })
  ];
}
