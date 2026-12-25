{
  config,
  inputs,
  pkgs,
}:
let
  kernel = inputs.blood-nix.lib.${pkgs.stdenv.hostPlatform.system}.buildBloodPackage {
    pname = "fleet-kernel";
    version = "0.1.0";
    src = ./kernel;
  };
  localLintTools = import ../../../repository/verification/tooling/local-lint/local-lint-tools.nix {
    inherit pkgs;
  };
  settings = (pkgs.formats.json { }).generate "fleet-kernel.json" {
    superproject = "${config.home.homeDirectory}/.dotfiles";
    superproject_remote = "Castrozan/.dotfiles";
    submodule = "agent-harness";
    submodule_remote = "Castrozan/agent-harness";
    branch = "main";
    checks = "machine-configuration/development/fleet-kernel/landing-checks/landing_failures.py";
    state_directory = "${config.xdg.stateHome}/fleet-kernel";
  };
in
pkgs.writeShellApplication {
  name = "fleet-kernel";
  runtimeInputs = [
    pkgs.git
    (pkgs.python312.withPackages (
      import ../../../agent-harness/quality/evaluations/instructions/python-packages.nix
    ))
    pkgs.nixfmt
    localLintTools.lint
  ];
  text = ''
    mapfile -t repository_variables < <(git rev-parse --local-env-vars)
    unset "''${repository_variables[@]}"
    export FLEET_KERNEL_CONFIG=${settings}
    exec ${kernel}/bin/fleet-kernel "$@"
  '';
}
