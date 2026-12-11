{
  lib,
  pkgs,
  username,
  ...
}:
let
  historyDirectory = "/private/var/db/dotfiles-observe";
  sourceDirectory = "${historyDirectory}/source";
  sourcePipe = "${sourceDirectory}/exec.fifo";
  diagnostics = "/var/log/dotfiles-observe-exec.log";
in
{
  system.activationScripts.preActivation.text = ''
    /usr/bin/install -d -m 0755 -o root -g wheel ${historyDirectory}
    /usr/bin/install -d -m 0700 -o root -g wheel ${sourceDirectory}
    test ! -L ${sourcePipe}
    if [ ! -p ${sourcePipe} ]; then
      /usr/bin/mkfifo -m 0600 ${sourcePipe}
    fi
  '';

  launchd.daemons = {
    dotfiles-observe-exec = {
      command = lib.escapeShellArgs [
        "${pkgs.python312}/bin/python3"
        "${./scripts}/execution_collector.py"
        "darwin"
        username
        sourcePipe
      ];
      serviceConfig = {
        UserName = "root";
        RunAtLoad = true;
        KeepAlive = true;
        ThrottleInterval = 5;
        StandardErrorPath = diagnostics;
      };
    };
    dotfiles-observe-native-source.serviceConfig = {
      ProgramArguments = [
        "/usr/bin/eslogger"
        "exec"
      ];
      UserName = "root";
      RunAtLoad = true;
      KeepAlive = true;
      ThrottleInterval = 30;
      StandardOutPath = sourcePipe;
      StandardErrorPath = diagnostics;
    };
  };
}
