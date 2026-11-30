{
  lib,
  pkgs,
  username,
  ...
}:
let
  auditctl = lib.getExe' pkgs.audit "auditctl";
  collector = pkgs.writeShellScript "dotfiles-audit-execution-collector" ''
    exec ${pkgs.python312}/bin/python3 ${./scripts}/execution_collector.py linux ${lib.escapeShellArg username} ${auditctl}
  '';
in
{
  security.audit = {
    enable = true;
    backlogLimit = 8192;
    rules = [
      "-A exclude,always -F msgtype=EXECVE"
      "-A exclude,always -F msgtype=PROCTITLE"
      "-a always,exit -F arch=b64 -S execve,execveat -F success=1 -k dotfiles-exec"
      "-a always,exit -F arch=b32 -S execve,execveat -F success=1 -k dotfiles-exec"
    ];
  };

  security.auditd.enable = true;
  systemd = {
    sockets.systemd-journald-audit.enable = false;
    services.audit.after = [ "auditd.service" ];
    services.auditd.restartTriggers = [ collector ];
  };

  environment.etc = {
    "audit/auditd.conf".text = ''
      write_logs = no
      q_depth = 8192
      overflow_action = syslog
    '';
    "audit/plugins.d/dotfiles-observe.conf".text = ''
      active = yes
      direction = out
      path = ${collector}
      type = always
      format = string
    '';
  };
}
