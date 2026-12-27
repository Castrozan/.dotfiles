{
  config,
  lib,
  pkgs,
  hostname,
  ...
}:
let
  webhookPort = "8791";
  webhookSecret = config.age.secrets."infrastructure/mac-ci-fallback-webhook-secret".path;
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
  runWithFallbackEnvironment = script: ''
    export PATH="${lib.makeBinPath [ pkgs.gh ]}:$PATH"
    export FALLBACK_JOB_PATH=${lib.escapeShellArg jobPath}
    export FALLBACK_JOB_GUARD=${pkgs.liveCheckoutPath ./scripts/refuse_jobs_outside_main.sh}
    export FALLBACK_RUNNER=${runnerThatKeepsTheSerialNumberPrivate}/bin/run.sh
    export FALLBACK_MACHINE=${hostname}
    exec ${pkgs.python312}/bin/python3 -u ${pkgs.liveCheckoutPath ./scripts}/${script} "$@"
  '';
  mac-ci-fallback = pkgs.writeShellScriptBin "mac-ci-fallback" (
    runWithFallbackEnvironment "mac_ci_fallback.py"
  );
  finished-run-webhook = pkgs.writeShellScript "finished-run-webhook" (
    runWithFallbackEnvironment "finished_run_webhook.py"
  );
in
{
  config = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
    home.packages = [ mac-ci-fallback ];

    custom.cloudflareTunnelConnector.anyHostnamePathRoute = {
      pathRegex = "^/mac-ci-fallback$";
      localServiceUrl = "http://127.0.0.1:${webhookPort}";
    };

    launchd.agents.mac-ci-fallback = {
      enable = true;
      config = {
        Label = "com.dotfiles.mac-ci-fallback";
        ProgramArguments = [ "${finished-run-webhook}" ];
        EnvironmentVariables.FALLBACK_WEBHOOK_SECRET_FILE = webhookSecret;
        inetdCompatibility.Wait = false;
        Sockets.Listeners = {
          SockNodeName = "127.0.0.1";
          SockServiceName = webhookPort;
          SockFamily = "IPv4";
        };
        ExitTimeOut = 90;
        StandardErrorPath = "/tmp/mac-ci-fallback.log";
      };
    };
  };
}
