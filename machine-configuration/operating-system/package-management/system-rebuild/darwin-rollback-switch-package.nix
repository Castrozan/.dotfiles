{ pkgs }:
let
  systemRebuildLockGuard = import ./system-rebuild-lock-package.nix {
    inherit pkgs;
  };
  rollbackActivation = import ./rollback-activation-package.nix { inherit pkgs; };
  switchScript = pkgs.writeShellScript "darwin-rollback-switch" (
    builtins.readFile ./scripts/darwin-rollback-switch
  );
in
pkgs.writeShellScript "guarded-darwin-rollback-switch" ''
  export PATH=${pkgs.nix}/bin:"$PATH"
  export PARALLEL_EVALUATOR="${pkgs.python312}/bin/python3 ${./scripts/nixos-staged-rebuild/parallel_evaluator.py}"
  export RUN_AT_INTERACTIVE_PRIORITY="${pkgs.python312}/bin/python3 ${./scripts/interactive-priority}/run_at_interactive_priority.py"
  export ROLLBACK_ACTIVATION=${rollbackActivation}
  export REBUILD_MEMORY_REPORTER=${import ./memory-metrics-package.nix { inherit pkgs; }}
  export RUN_WITH_LOCAL_SUBMODULES=${import ./local-submodule-fetch-package.nix { inherit pkgs; }}
  export LOOK_UP_MISSING_OUTPUTS=${import ./binary-cache-lookup-package.nix { inherit pkgs; }}
  export REFUSE_KNOWN_BUILD_FAILURES=${import ./known-build-failures-package.nix { inherit pkgs; }}
  [ -z "''${REBUILD_PACKAGES_ROOT:-}" ] || exec ${switchScript} "$@"
  exec ${systemRebuildLockGuard} ${switchScript} "$@"
''
