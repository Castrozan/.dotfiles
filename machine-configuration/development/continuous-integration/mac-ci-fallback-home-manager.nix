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
  queued-job-webhook = pkgs.writeShellScript "queued-job-webhook" ''
    export PATH="${lib.makeBinPath [ pkgs.gh ]}:$PATH"
    export FALLBACK_JOB_PATH=${lib.escapeShellArg jobPath}
    export FALLBACK_JOB_GUARD=${pkgs.liveCheckoutPath ./scripts/refuse_jobs_outside_main.sh}
    export FALLBACK_RUNNER=${runnerThatKeepsTheSerialNumberPrivate}/bin/run.sh
    export FALLBACK_MACHINE=${hostname}
    exec /usr/bin/caffeinate -i ${pkgs.python312}/bin/python3 -u ${pkgs.liveCheckoutPath ./scripts}/queued_job_webhook.py
  '';
in
{
  config = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
    custom.cloudflareTunnelConnector.anyHostnamePathRoute = {
      pathRegex = "^/mac-ci-fallback$";
      localServiceUrl = "http://127.0.0.1:${webhookPort}";
    };

    launchd.agents.mac-ci-fallback = {
      enable = true;
      config = {
        Label = "com.dotfiles.mac-ci-fallback";
        ProgramArguments = [ "${queued-job-webhook}" ];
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
