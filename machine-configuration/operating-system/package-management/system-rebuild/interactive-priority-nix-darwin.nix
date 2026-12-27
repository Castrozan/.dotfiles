{ pkgs, ... }:
let
  ownerOnlySocketMode = 384;
in
{
  launchd.daemons.dotfiles-interactive-priority.serviceConfig = {
    ProgramArguments = [
      "${pkgs.python312}/bin/python3"
      "${./scripts/interactive-priority}/serve_one_command.py"
    ];
    ProcessType = "Interactive";
    inetdCompatibility.Wait = false;
    Sockets.Listeners = {
      SockPathName = "/var/run/dotfiles-interactive-priority.sock";
      SockPathMode = ownerOnlySocketMode;
    };
    StandardErrorPath = "/var/log/dotfiles-interactive-priority.log";
  };
}
