{
  lib,
  pkgs,
  hostname,
  ...
}:
let
  runnerThatKeepsTheSerialNumberPrivate = pkgs.github-runner.overrideAttrs (runner: {
    postPatch = runner.postPatch + ''
      substituteInPlace src/Runner.Worker/JobExtension.cs src/Runner.Worker/JobRunner.cs \
        --replace-fail '{Environment.MachineName}' '${hostname}'
    '';
    doCheck = false;
  });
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
    export FALLBACK_RUNNER=${runnerThatKeepsTheSerialNumberPrivate}/bin/run.sh
    export FALLBACK_MACHINE=${hostname}
    exec ${pkgs.python312}/bin/python3 -u ${./scripts}/mac_ci_fallback.py "$@"
  '';
in
{
  config = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
    home.packages = [ mac-ci-fallback ];

    launchd.agents.mac-ci-fallback = {
      enable = true;
      config = {
        Label = "com.dotfiles.mac-ci-fallback";
        ProgramArguments = [ "${mac-ci-fallback}/bin/mac-ci-fallback" ];
        RunAtLoad = true;
        StartInterval = 300;
        ExitTimeOut = 90;
        StandardOutPath = "/tmp/mac-ci-fallback.log";
        StandardErrorPath = "/tmp/mac-ci-fallback.log";
      };
    };
  };
}
