{
  config,
  lib,
  pkgs,
  ...
}:
let
  maxMapConfiguration = config.maxMap;

  applicationSubmodule = lib.types.submodule {
    options = {
      running = lib.mkOption {
        type = lib.types.str;
        description = "Shell command that exits 0 while the application runs.";
      };
      stop = lib.mkOption {
        type = lib.types.str;
        description = "Shell command that stops the application.";
      };
      start = lib.mkOption {
        type = lib.types.str;
        description = "Shell command that starts the application and returns without waiting for it to exit.";
      };
    };
  };

  optimizationSubmodule = lib.types.submodule {
    options = {
      active = lib.mkOption {
        type = lib.types.str;
        description = "Shell command that exits 0 while the optimization is on.";
      };
      enable = lib.mkOption {
        type = lib.types.str;
        description = "Shell command that turns the optimization on.";
      };
      disable = lib.mkOption {
        type = lib.types.str;
        description = "Shell command that turns the optimization off.";
      };
    };
  };

  maxMapDefinition = pkgs.writeText "max-map-definition.json" (
    builtins.toJSON {
      inherit (maxMapConfiguration) applications optimizations;
    }
  );

  maxMapCommand = pkgs.writeShellApplication {
    name = "max-map";
    runtimeInputs = [ pkgs.procps ];
    text = ''
      export MAX_MAP_DEFINITION=${maxMapDefinition}
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/max_map} "$@"
    '';
  };

  maxMapAlias = pkgs.writeShellScriptBin "mm" ''
    exec ${lib.getExe maxMapCommand} "$@"
  '';
in
{
  options.maxMap = {
    applications = lib.mkOption {
      type = lib.types.attrsOf applicationSubmodule;
      default = { };
      description = "Applications max-map stops for a heavy workload and restarts afterwards.";
    };
    optimizations = lib.mkOption {
      type = lib.types.attrsOf optimizationSubmodule;
      default = { };
      description = "Optimizations max-map enables for a heavy workload and disables afterwards.";
    };
  };

  config =
    lib.mkIf (maxMapConfiguration.applications != { } || maxMapConfiguration.optimizations != { })
      {
        home.packages = [
          maxMapCommand
          maxMapAlias
        ];
      };
}
