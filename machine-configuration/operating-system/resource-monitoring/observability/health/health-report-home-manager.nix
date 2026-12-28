{
  config,
  lib,
  pkgs,
  hostname,
  ...
}:
let
  privateReportPath =
    ../../../private-configuration + "/operating-system/health-check/health-report-home-manager.nix";
  notificationCommand = config.healthCheck.report.notificationCommand;
  checkIntervalSeconds = 600;
  searchPath = lib.concatStringsSep ":" [
    "/etc/profiles/per-user/${config.home.username}/bin"
    "/run/current-system/sw/bin"
    "/usr/bin"
    "/bin"
    "/usr/sbin"
    "/sbin"
  ];
  reportArguments = [
    "${pkgs.python312}/bin/python3"
    "${./scripts/health_report.py}"
    hostname
  ]
  ++ notificationCommand;
in
{
  imports = lib.optional (builtins.pathExists privateReportPath) privateReportPath;

  options.healthCheck.report.notificationCommand = lib.mkOption {
    type = lib.types.listOf lib.types.str;
    default = [ ];
    description = "Command that receives a message about new health-check failures as its last argument. The scheduled report stays off while this is empty.";
  };

  config = lib.mkIf (notificationCommand != [ ]) (
    lib.mkMerge [
      {
        healthCheck.probes = [
          {
            category = "disk";
            name = "20 GiB free at home";
            probe = ''test "$(df --output=avail --block-size=1G "$HOME" | tail -n 1)" -ge 20'';
          }
        ];
      }
      (lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
        systemd.user.services.health-report = {
          Unit.Description = "Report new health-check failures";
          Service = {
            Type = "oneshot";
            Nice = 10;
            TimeoutStartSec = "10min";
            Environment = "PATH=${searchPath}";
            ExecStart = lib.escapeShellArgs reportArguments;
          };
        };
        systemd.user.timers.health-report = {
          Unit.Description = "Check for new health-check failures";
          Timer = {
            OnStartupSec = "5min";
            OnUnitInactiveSec = "${toString checkIntervalSeconds}s";
          };
          Install.WantedBy = [ "timers.target" ];
        };
      })
      (lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
        launchd.agents.health-report = {
          enable = true;
          config = {
            Label = "com.dotfiles.health-report";
            ProgramArguments = reportArguments;
            EnvironmentVariables.PATH = searchPath;
            StartInterval = checkIntervalSeconds;
            ProcessType = "Background";
            StandardOutPath = "/tmp/health-report.log";
            StandardErrorPath = "/tmp/health-report.log";
          };
        };
      })
    ]
  );
}
