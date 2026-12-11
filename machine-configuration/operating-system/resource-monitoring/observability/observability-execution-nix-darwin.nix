{
  lib,
  pkgs,
  username,
  ...
}:
let
  historyDirectory = "/private/var/db/dotfiles-observe";
  sourceDirectory = "${historyDirectory}/source";
  sourceSocket = "${sourceDirectory}/exec.sock";
  ownerOnlySocketMode = 384;
  diagnostics = "/var/log/dotfiles-observe-exec.log";
in
{
  system.activationScripts.preActivation.text = ''
    /usr/bin/install -d -m 0755 -o root -g wheel ${historyDirectory}
    /usr/bin/install -d -m 0700 -o root -g wheel ${sourceDirectory}
  '';

  launchd.daemons = {
    dotfiles-observe-exec = {
      command = lib.escapeShellArgs [
        "${pkgs.python312}/bin/python3"
        "${./scripts}/execution_collector.py"
        "darwin"
        username
        sourceSocket
      ];
      serviceConfig = {
        UserName = "root";
        RunAtLoad = true;
        KeepAlive = true;
        ThrottleInterval = 30;
        StandardErrorPath = diagnostics;
      };
    };
    dotfiles-observe-native-source.serviceConfig = {
      ProgramArguments = [
        "/usr/bin/eslogger"
        "exec"
      ];
      UserName = "root";
      inetdCompatibility.Wait = false;
      Sockets.Listeners = {
        SockPathName = sourceSocket;
        SockPathMode = ownerOnlySocketMode;
      };
      StandardErrorPath = diagnostics;
    };
  };
}
