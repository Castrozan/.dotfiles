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
  export ROLLBACK_ACTIVATION=${rollbackActivation}
  export REBUILD_MEMORY_REPORTER=${import ./memory-metrics-package.nix { inherit pkgs; }}
  export REFUSE_KNOWN_BUILD_FAILURES=${import ./known-build-failures-package.nix { inherit pkgs; }}
  exec ${systemRebuildLockGuard} ${switchScript} "$@"
''
