{
  config,
  lib,
  pkgs,
  ...
}:
let
  healthCheckLib = import ./health-probe-library.nix { inherit lib; };

  probeSubmodule = lib.types.submodule {
    options = {
      category = lib.mkOption {
        type = lib.types.enum [
          "bin"
          "app"
          "config"
          "daemon"
          "secret"
          "auth"
          "nix"
          "job"
        "disk"
        "misc"
        ];
        description = "Probe category for --category filtering.";
      };
      name = lib.mkOption {
        type = lib.types.str;
        description = "Human-readable probe label.";
      };
      probe = lib.mkOption {
        type = lib.types.lines;
        description = "Bash snippet that exits 0 on success. Build via healthCheckLib helpers; do not write raw shell at the call site.";
      };
      applicableWhen = lib.mkOption {
        type = lib.types.nullOr lib.types.lines;
        default = null;
        description = "Bash snippet deciding whether the probe applies right now. Exit 0 runs the probe; any non-zero exit skips it and its stdout is shown as the reason. Use for components that are dormant by design outside their schedule, so their absence never reads as a failure.";
      };
    };
  };

  healthCheckScript = import ./health-script.nix {
    inherit pkgs lib;
    inherit (config.healthCheck) probes;
  };
in
{
  imports = [ ./health-report-home-manager.nix ];

  options.healthCheck = {
    probes = lib.mkOption {
      type = lib.types.listOf probeSubmodule;
      default = [ ];
      description = "Liveness probes. Each module appends its own via healthCheckLib helpers.";
    };
    command = lib.mkOption {
      type = lib.types.str;
      readOnly = true;
      description = "Program behind `dotfiles-observe health`, built into the store so it works while the checkout is broken.";
    };
  };

  config = {
    _module.args.healthCheckLib = healthCheckLib;
    healthCheck.command = "${healthCheckScript}/bin/health-check";
  };
}
