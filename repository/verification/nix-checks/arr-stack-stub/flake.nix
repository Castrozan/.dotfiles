{
  description = "Public stand-in for the private arr-stack input so CI never fetches it";

  outputs = _: {
    nixosModules.default =
      { lib, ... }:
      let
        unconstrainedSettings = lib.mkOption {
          type = lib.types.lazyAttrsOf lib.types.anything;
          default = { };
        };
      in
      {
        options = {
          services.arrStack = unconstrainedSettings;
          custom.arrMediaLoginRateLimitProxy = unconstrainedSettings;
          custom.arrStackOnDemandSupervisor.enable = lib.mkEnableOption "arr stack on-demand supervisor";
        };
      };

    nixosModules.stremio = { pkgs, ... }: {
      systemd.services.stremio-streaming-server.serviceConfig.ExecStart = "${pkgs.coreutils}/bin/true";
      systemd.services.stremio-comet.serviceConfig.ExecStart = "${pkgs.coreutils}/bin/true";
    };

    homeManagerModules.stremio = { lib, ... }: {
      options.services.stremioWeb = lib.mkOption {
        type = lib.types.lazyAttrsOf lib.types.anything;
        default = { };
      };
    };
  };
}
