{ lib, pkgs, ... }:
let
  jobPath = lib.concatStringsSep ":" [
    (lib.makeBinPath [
      pkgs.rustup
      pkgs.cmake
    ])
    "/run/current-system/sw/bin"
    "/usr/bin"
    "/bin"
    "/usr/sbin"
    "/sbin"
  ];
  mac-ci-fallback = pkgs.writeShellScriptBin "mac-ci-fallback" ''
    export PATH="${lib.makeBinPath [ pkgs.gh ]}:$PATH"
    export FALLBACK_JOB_PATH=${lib.escapeShellArg jobPath}
    export FALLBACK_JOB_GUARD=${./scripts/refuse_jobs_outside_main.sh}
    export FALLBACK_RUNNER=${pkgs.github-runner}/bin/run.sh
    exec ${pkgs.python312}/bin/python3 -u ${./scripts}/mac_ci_fallback.py "$@"
  '';
in
{
  home.packages = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin [ mac-ci-fallback ];
}
