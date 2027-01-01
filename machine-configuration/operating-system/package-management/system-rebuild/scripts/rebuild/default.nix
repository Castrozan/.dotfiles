{
  inputs,
  pkgs,
  hostname,
}:
let
  exclusiveRunLock = import ../../../../../../agent-harness/session-control/exclusive-run-lock-package.nix {
    inherit pkgs;
  };
  stagedRebuild =
    if pkgs.stdenv.hostPlatform.isLinux then
      import ../../nixos-staged-rebuild-package.nix { inherit pkgs; }
    else
      {
        prefetch = "";
        rebuild = "";
      };
  darwinRollbackSwitch =
    if pkgs.stdenv.hostPlatform.isDarwin then
      import ../../darwin-rollback-switch-package.nix { inherit pkgs; }
    else
      "";
  memoryReporter = import ../../memory-metrics-package.nix { inherit pkgs; };
  release = inputs.blood-nix.legacyPackages.${pkgs.stdenv.hostPlatform.system}.blood_0_0_30;
  rebuild = release.buildBloodPackage {
    pname = "rebuild";
    version = "0.1.0";
    src = ./.;
    entry = "rebuild.main";
    doCheck = false;
  };
in
pkgs.runCommand "rebuild" { nativeBuildInputs = [ pkgs.makeBinaryWrapper ]; } ''
  makeBinaryWrapper ${rebuild}/bin/rebuild $out/bin/rebuild \
    --set REBUILD_MACHINE_ALIAS '${hostname}' \
    --set REBUILD_EXCLUSIVE_RUN_LOCK_DIRECTORY '${exclusiveRunLock}/libexec/exclusive-run-lock' \
    --set EXCLUSIVE_RUN_SCOPE_PYTHON '${pkgs.python312}/bin/python3' \
    --set NIXOS_REBUILD_PREFETCH '${stagedRebuild.prefetch}' \
    --set NIXOS_STAGED_REBUILD '${stagedRebuild.rebuild}' \
    --set DARWIN_ROLLBACK_SWITCH '${darwinRollbackSwitch}' \
    --set REBUILD_MEMORY_REPORTER '${memoryReporter}' \
    --set REBUILD_MEMORY_SYSTEM '${pkgs.stdenv.hostPlatform.system}' \
    --suffix PATH : ${pkgs.bash}/bin
''
