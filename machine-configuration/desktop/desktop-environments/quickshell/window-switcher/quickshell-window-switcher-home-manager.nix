{
  pkgs,
  inputs,
  isNixOS,
  ...
}:
let
  nixglWrap = import ../../../../../repository/nix-library/nixgl-wrap.nix {
    inherit pkgs inputs isNixOS;
  };

  quickshellPackage = nixglWrap.wrapWithNixGLIntel {
    package = pkgs.quickshell;
    binaries = [ "quickshell" ];
  };
in
{
  home.packages = [ quickshellPackage ];

  xdg.configFile."quickshell/switcher" = {
    source = inputs.quickshell-workspace-tools + "/switcher";
    recursive = true;
  };

  systemd.user.services.quickshell-switcher = {
    Unit = {
      Description = "Quickshell window switcher with thumbnails";
      After = [ "graphical-session.target" ];
      PartOf = [ "graphical-session.target" ];
      ConditionEnvironment = "WAYLAND_DISPLAY";
      X-Restart-Triggers = [ "${quickshellPackage}" ];
    };

    Service = {
      Type = "simple";
      ExecStart = "${quickshellPackage}/bin/quickshell -c switcher";
      Environment = [
        "QT_QPA_PLATFORM=wayland"
        "QS_DROP_EXPENSIVE_FONTS=1"
      ];
      Restart = "always";
      RestartSec = "1s";
    };

    Install = {
      WantedBy = [ "graphical-session.target" ];
    };
  };
}
