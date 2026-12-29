{ pkgs, hostname }:
let
  exclusiveRunLock =
    import ../../../../../../agent-harness/session-control/exclusive-run-lock-package.nix
      {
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
in
pkgs.runCommand "rebuild" { } ''
  mkdir -p $out/bin $out/libexec/rebuild/backends

  install -m 0755 ${./rebuild} $out/bin/rebuild
  install -m 0644 ${./rebuild_job.py} $out/libexec/rebuild/rebuild_job.py
  install -m 0644 ${./rebuild_job_record.py} $out/libexec/rebuild/rebuild_job_record.py
  install -m 0644 ${./rebuild_supervisor.py} $out/libexec/rebuild/rebuild_supervisor.py
  install -m 0644 ${./rebuild_preemption.py} $out/libexec/rebuild/rebuild_preemption.py
  install -m 0644 ${./rebuild_wait.py} $out/libexec/rebuild/rebuild_wait.py
  install -m 0644 ${./rebuild_notice.py} $out/libexec/rebuild/rebuild_notice.py
  install -m 0644 ${./package_update.py} $out/libexec/rebuild/package_update.py
  install -m 0644 ${./package_build.py} $out/libexec/rebuild/package_build.py
    install -m 0644 ${./set_aside.py} $out/libexec/rebuild/set_aside.py
  install -m 0644 ${./rebuild_source.py} $out/libexec/rebuild/rebuild_source.py
  install -m 0644 ${./stale_checkout_changes.py} $out/libexec/rebuild/stale_checkout_changes.py
  install -m 0644 ${./backends/nixos} $out/libexec/rebuild/backends/nixos
  install -m 0644 ${./backends/darwin} $out/libexec/rebuild/backends/darwin
  install -m 0644 ${./backends/home-manager} $out/libexec/rebuild/backends/home-manager

  substituteInPlace $out/bin/rebuild \
    --replace-fail '@machineAlias@' '${hostname}' \
    --replace-fail '@exclusiveRunLockHelper@' '${exclusiveRunLock}/libexec/exclusive-run-lock/exclusive-run-lock.sh' \
    --replace-fail '@exclusiveRunScopePython@' '${pkgs.python312}/bin/python3' \
    --replace-fail '@nixosRebuildPrefetch@' '${stagedRebuild.prefetch}' \
    --replace-fail '@nixosStagedRebuild@' '${stagedRebuild.rebuild}' \
    --replace-fail '@darwinRollbackSwitch@' '${darwinRollbackSwitch}' \
    --replace-fail '@memoryReporter@' '${memoryReporter}' \
    --replace-fail '@memorySystem@' '${pkgs.stdenv.hostPlatform.system}' \
    --replace-fail '@jobPython@' '${pkgs.python312}/bin/python3' \
    --replace-fail '@jobControl@' "$out/libexec/rebuild/rebuild_job.py" \
    --replace-fail '@packageUpdate@' "$out/libexec/rebuild/package_update.py" \
    --replace-fail '@backendsDirectory@' "$out/libexec/rebuild/backends"

  substituteInPlace $out/bin/rebuild \
    --replace-fail '#!/usr/bin/env bash' '#!${pkgs.bash}/bin/bash'
''
