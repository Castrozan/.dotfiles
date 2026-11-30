{ pkgs, username, ... }:
{
  launchd.daemons.dotfiles-observe-exec.serviceConfig = {
    ProgramArguments = [
      "${pkgs.python312}/bin/python3"
      "${./scripts}/execution_collector.py"
      "darwin"
      username
      ""
    ];
    UserName = "root";
    RunAtLoad = true;
    KeepAlive = true;
    ThrottleInterval = 30;
    StandardErrorPath = "/var/log/dotfiles-observe-exec.log";
  };
}
