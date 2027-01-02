{ pkgs, username, ... }:
let
  label = "com.dotfiles.memory-guard";
  logPath = "/var/log/memory-guard.log";
  rotatedLogKilobytes = 1024;
  keptRotatedLogs = 3;
in
{
  launchd.daemons.memory-guard.serviceConfig = {
    Label = label;
    ProgramArguments = [
      "${pkgs.python312}/bin/python3"
      "-B"
      "${./scripts}/memory_guard.py"
      username
    ];
    RunAtLoad = true;
    KeepAlive = true;
    ProcessType = "Interactive";
    Nice = -20;
    StandardOutPath = logPath;
    StandardErrorPath = logPath;
  };

  environment.etc."newsyslog.d/${label}.conf".text = ''
    ${logPath} 644 ${toString keptRotatedLogs} ${toString rotatedLogKilobytes} * N
  '';
}
