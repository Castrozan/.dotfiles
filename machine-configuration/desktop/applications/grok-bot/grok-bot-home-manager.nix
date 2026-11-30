{ lib, pkgs, ... }:
let
  grokBot = pkgs.callPackage ./package.nix { };
in
{
  home.packages = [ grokBot ];

  systemd.user.services.grok-bot = {
    Unit = {
      Description = "Grok Bot desktop app";
      PartOf = [ "graphical-session.target" ];
    };
    Service = {
      ExecStart = lib.getExe grokBot;
      Restart = "always";
      RestartSec = 10;
    };
    Install.WantedBy = [ "graphical-session.target" ];
  };
}
