{ pkgs, ... }:
let
  hyprlandPythonLibraryPath = pkgs.liveCheckoutPath ../scripts/lib;

  daemonPackage = pkgs.writeShellScriptBin "hypr-focus-daemon" ''
    export PYTHONPATH="${hyprlandPythonLibraryPath}:''${PYTHONPATH:-}"
    exec ${pkgs.python312}/bin/python3 -P ${pkgs.liveCheckoutPath ../scripts/windows/focus_daemon.py} "$@"
  '';
in
{
  systemd.user.services.hypr-focus-daemon = {
    Unit = {
      Description = "Hyprland focus daemon";
      After = [ "graphical-session.target" ];
      PartOf = [ "graphical-session.target" ];
      ConditionEnvironment = "WAYLAND_DISPLAY";
    };
    Service = {
      ExecStart = "${daemonPackage}/bin/hypr-focus-daemon";
      Restart = "on-failure";
      RestartSec = 2;
    };
    Install = {
      WantedBy = [ "graphical-session.target" ];
    };
  };
}
