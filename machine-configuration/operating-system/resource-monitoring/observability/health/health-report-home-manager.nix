{
  config,
  lib,
  pkgs,
  hostname,
  ...
}:
let
  privateReportPath =
    ../../../../../private-configuration
    + "/operating-system/resource-monitoring/observability/health-report-home-manager.nix";
  notificationCommand = config.healthCheck.report.notificationCommand;
  checkIntervalSeconds = 600;
  probeTimeoutSeconds = 60;
  searchPath = lib.concatStringsSep ":" [
    "/etc/profiles/per-user/${config.home.username}/bin"
    "/run/current-system/sw/bin"
    "/usr/bin"
    "/bin"
    "/usr/sbin"
    "/sbin"
  ];
  reportSources = pkgs.runCommand "health-report-python-sources" { } ''
    mkdir -p "$out"
    cp ${./scripts/health_report.py} "$out/health_report.py"
    cp ${../scripts/job_runs.py} "$out/job_runs.py"
  '';
  reportArguments = [
    "${pkgs.python312}/bin/python3"
    "${reportSources}/health_report.py"
    config.healthCheck.command
    hostname
  ]
  ++ notificationCommand;
in
{
  imports = lib.optional (builtins.pathExists privateReportPath) privateReportPath;

  options.healthCheck.report.notificationCommand = lib.mkOption {
    type = lib.types.listOf lib.types.str;
    default = [ ];
    description = "Command that receives a message about new health failures as its last argument. The scheduled report stays off while this is empty.";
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
          Unit.Description = "Report new health failures";
          Service = {
            Type = "oneshot";
            Nice = 10;
            TimeoutStartSec = "10min";
            Environment = [
              "PATH=${searchPath}"
              "HEALTH_CHECK_PROBE_TIMEOUT_SECONDS=${toString probeTimeoutSeconds}"
            ];
            ExecStart = lib.escapeShellArgs reportArguments;
          };
        };
        systemd.user.timers.health-report = {
          Unit.Description = "Check for new health failures";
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
            EnvironmentVariables = {
              PATH = searchPath;
              HEALTH_CHECK_PROBE_TIMEOUT_SECONDS = toString probeTimeoutSeconds;
            };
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
