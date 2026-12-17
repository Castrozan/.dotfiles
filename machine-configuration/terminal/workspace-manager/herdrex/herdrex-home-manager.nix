{
  config,
  lib,
  pkgs,
  latest,
  hostname,
  ...
}:
let
  socketPath = (import ./herdrex-endpoints.nix).${hostname} or null;
  herdrexPackage = import ./herdrex-package.nix { inherit latest; };
in
{
  config = lib.mkIf (socketPath != null && pkgs.stdenv.hostPlatform.isLinux) {
    home.packages = [ herdrexPackage ];

    systemd.user.services.herdrex = {
      Unit = {
        Description = "Herdrex Rex host for the shared Herdr server";
        After = [ "herdr.service" ];
        Wants = [ "herdr.service" ];
      };
      Service = {
        ExecStart = "${herdrexPackage}/bin/herdrex --listen unix://${socketPath}";
        Environment = [ "HOME=${config.home.homeDirectory}" ];
        Restart = "always";
        RestartSec = 2;
      };
      Install.WantedBy = [ "default.target" ];
    };
  };
}
