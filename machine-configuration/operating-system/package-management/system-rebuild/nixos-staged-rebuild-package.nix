{ pkgs }:
let
  systemRebuildLockGuard = import ./system-rebuild-lock-package.nix {
    inherit pkgs;
  };
  sentinelGuard = pkgs.writeShellScript "nixos-rebuild-guard" (
    builtins.readFile ./scripts/nixos-rebuild-guard
  );
  stagedScripts = pkgs.runCommand "nixos-staged-rebuild-scripts" { } ''
    mkdir -p $out
    install -m 0644 ${./scripts/nixos-staged-rebuild}/*.py $out/
    install -m 0644 ${./scripts/nixos-staged-rebuild/memory_components.nix} $out/memory_components.nix
    install -m 0755 ${./scripts/nixos-staged-rebuild/staged-rebuild} $out/staged-rebuild
    install -m 0755 ${./scripts/nixos-staged-rebuild/prefetch-rebuild} $out/prefetch-rebuild
    substituteInPlace $out/staged-rebuild $out/prefetch-rebuild \
      --replace-fail '#!/usr/bin/env bash' '#!${pkgs.bash}/bin/bash' \
      --replace-fail '$NIXOS_STAGED_REBUILD_PYTHON' '${pkgs.python3}/bin/python3' \
      --replace-fail '$NIXOS_STAGED_REBUILD_SCRIPTS' "$out"
  '';
  runtimeEnvironment = ''
    export PATH=${
      pkgs.lib.makeBinPath [
        pkgs.nix
        pkgs.git
        pkgs.coreutils
        pkgs.util-linux
      ]
    }:"$PATH"
    export PYTHONPATH=${pkgs.nixos-rebuild-ng}/${pkgs.python3.sitePackages}
    export PYTHONNOUSERSITE=true
    export GC_INITIAL_HEAP_SIZE=500000000
    export REBUILD_COMMAND_TIME=${pkgs.time}/bin/time
    export ROLLBACK_ACTIVATION=${import ./rollback-activation-package.nix { inherit pkgs; }}
    export RUN_WITH_LOCAL_SUBMODULES=${import ./local-submodule-fetch-package.nix { inherit pkgs; }}
    export LOOK_UP_MISSING_OUTPUTS=${import ./binary-cache-lookup-package.nix { inherit pkgs; }}
    export REFUSE_KNOWN_BUILD_FAILURES=${import ./known-build-failures-package.nix { inherit pkgs; }}
  '';
  lockingEnvironment = ''
    [ -n "''${REBUILD_PACKAGES_ROOT:-}" ] || export SYSTEM_REBUILD_LOCK_GUARD=${systemRebuildLockGuard}
  '';
in
{
  prefetch = pkgs.writeShellScript "nixos-rebuild-prefetch" ''
    ${runtimeEnvironment}
    ${lockingEnvironment}
    exec ${stagedScripts}/prefetch-rebuild "$@"
  '';
  rebuild = pkgs.writeShellScript "nixos-staged-rebuild" ''
    ${runtimeEnvironment}
    ${lockingEnvironment}
    export REAL_NIXOS_REBUILD=${stagedScripts}/staged-rebuild
    [ -z "''${REBUILD_PACKAGES_ROOT:-}" ] || exec ${stagedScripts}/staged-rebuild "$@"
    exec ${sentinelGuard} "$@"
  '';
}
