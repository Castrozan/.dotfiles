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
    extraTestFlags = [ "--timeout=120" ];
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
    user_model = "${config.home.homeDirectory}/.dotfiles/private-configuration/agent-harness/user-model";
    transcripts = "${config.home.homeDirectory}/.claude/projects";
  };
  kernelWithItsTools = pkgs.writeShellApplication {
    name = "fleet-kernel";
    runtimeInputs = [
      pkgs.git
      (import ../../../repository/verification/tooling/python-test-environment.nix {
        inherit pkgs inputs;
      })
      pkgs.nixfmt
      localLintTools.lint
    ];
    text = ''
      mapfile -t repository_variables < <(git rev-parse --local-env-vars)
      unset "''${repository_variables[@]}"
      exec ${kernel}/bin/fleet-kernel "$@"
    '';
  };
  kernelStartedOnEveryCommand = pkgs.runCommand "fleet-kernel-unwrapped" { } ''
    mkdir -p $out/bin
    ln -s ${kernel}/bin/fleet-kernel $out/bin/fleet-kernel-unwrapped
    install -D -m 444 ${settings} $out/share/fleet-kernel/config.json
  '';
in
pkgs.symlinkJoin {
  name = "fleet-kernel";
  paths = [
    kernelWithItsTools
    kernelStartedOnEveryCommand
  ];
}
