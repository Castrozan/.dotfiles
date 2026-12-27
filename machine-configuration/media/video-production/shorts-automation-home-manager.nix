{
  config,
  lib,
  pkgs,
  latest,
  inputs,
  hostname,
  ...
}:
let
  videoDownload = import ../video-download/video-download-package.nix { inherit pkgs latest; };
  directory = pkgs.liveCheckoutPath ../../../tools/shorts-automation;
  speech = inputs.agent-api.packages.${pkgs.stdenv.hostPlatform.system}.media-speech;
  configuration = pkgs.writeText "shorts-production-config.json" (
    builtins.toJSON {
      channel_id = "UC6Vso0wnLrqyf60Nn-rrpfw";
      channel_handle = "@realslimshady1375";
      timezone = "America/Sao_Paulo";
      hours = [
        9
        15
        21
      ];
      model = "claude-opus-5-6";
      publisher = "youtube-studio";
      browser_profile = "shorts";
      browser_profile_id = "prof_474a744f";
      paid_image_generation = false;
      provider_overage = false;
    }
  );
  opencli =
    import ../../../agent-harness/agent-instructions/skills/workstation/browser/install/opencli-jobs.nix
      {
        inherit pkgs;
        nodejs = pkgs.nodejs_22;
        muteAudio = true;
      };
  browser = pkgs.writeShellScriptBin "shorts-browser" ''
    export SHORTS_OPENCLI=${opencli.command}/bin/opencli
    export SHORTS_CONFIGURATION=${configuration}
    exec ${pkgs.python312}/bin/python3 ${directory}/scripts/shorts_browser.py "$@"
  '';
  browserServer = pkgs.writeShellScript "shorts-browser-server" ''
    export SHORTS_OPENCLI=${opencli.command}/bin/opencli
    export SHORTS_CONFIGURATION=${configuration}
    exec ${opencli.runner}/bin/opencli-run --profile shorts --timeout 7800 -- ${pkgs.python312}/bin/python3 ${directory}/scripts/shorts_browser_server.py
  '';
  browserReady = pkgs.writeShellScript "shorts-browser-ready" ''
    export SHORTS_OPENCLI=${opencli.command}/bin/opencli
    export SHORTS_CONFIGURATION=${configuration}
    exec ${pkgs.python312}/bin/python3 ${directory}/scripts/shorts_browser_start.py
  '';
  libclang = pkgs.llvmPackages.libclang;
  graphicsLibraries = lib.makeLibraryPath [
    pkgs.freetype
    pkgs.fontconfig
    pkgs.vulkan-loader
  ];
  nativeBuildEnvironment = lib.optionalString pkgs.stdenv.isLinux ''
    export CARGO_TARGET_DIR=${config.home.homeDirectory}/clawde/shorts/native-kit/target
    export LIBCLANG_PATH=${libclang.lib}/lib
    export BINDGEN_EXTRA_CLANG_ARGS="-isystem ${pkgs.glibc.dev}/include -isystem ${libclang.lib}/lib/clang/${lib.versions.major libclang.version}/include"
    export LIBRARY_PATH=${graphicsLibraries}
    export LD_LIBRARY_PATH=${graphicsLibraries}:/run/opengl-driver/lib
  '';
  production = pkgs.writeShellScriptBin "shorts-production" ''
    ${nativeBuildEnvironment}
    export PATH=${
      lib.makeBinPath (
        [
          browser
          speech
          pkgs.ffmpeg
          videoDownload
          pkgs.git
          pkgs.bash
        ]
        ++ lib.optionals pkgs.stdenv.isLinux [ pkgs.systemd ]
      )
    }:"${config.home.profileDirectory}/bin:$PATH"
    export SHORTS_CLAUDE=${config.claude.unwrappedPackage}/bin/claude
    export SHORTS_OPENCLI=${opencli.command}/bin/opencli
    export SHORTS_GOAL_PROMPT=${directory}/goal.txt
    export SHORTS_CONFIGURATION=${configuration}
    export SHORTS_RUNBOOK=${directory}/RUNBOOK.md
    export SHORTS_RECOVERY_GOAL=${directory}/recovery-goal.txt
    exec ${pkgs.python312}/bin/python3 ${directory}/scripts/shorts_production.py "$@"
  '';
in
{
  home.packages = [
    production
    browser
  ];
  home.activation.importOpencliShortsProfile = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    $DRY_RUN_CMD ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ../../../tools/opencli-jobs/scripts}/opencli/import_opencli_profile.py \
      ${lib.escapeShellArg "${config.home.homeDirectory}/.pinchtab/profiles/prof_474a744f"} \
      ${lib.escapeShellArg "${config.home.homeDirectory}/.local/share/opencli/profiles/shorts"}
  '';
  systemd.user = lib.mkIf (pkgs.stdenv.isLinux && hostname == "chise") {
    services = {
      shorts-browser = {
        Unit = {
          Description = "On-demand headless browser for the authorized Shorts profile";
          PartOf = [ "shorts-production.service" ];
          StopWhenUnneeded = true;
        };
        Service = {
          ExecStart = browserServer;
          ExecStartPost = browserReady;
          SuccessExitStatus = 143;
          TimeoutStartSec = 90;
          TimeoutStopSec = 30;
          Restart = "on-failure";
          RestartSec = 5;
          KillMode = "control-group";
        };
      };
      shorts-production = {
        Unit = {
          Description = "Research, direct, verify and publish one original YouTube Short";
          Requires = [ "shorts-browser.service" ];
          After = [ "shorts-browser.service" ];
        };
        Service = {
          Type = "oneshot";
          ExecStart = "${production}/bin/shorts-production run";
          TimeoutStartSec = "125min";
          KillMode = "control-group";
          Nice = 10;
          WorkingDirectory = config.home.homeDirectory;
          Environment = [ "TZ=America/Sao_Paulo" ];
        };
      };
      shorts-recovery = {
        Unit = {
          Description = "Recover one explicitly queued held Short";
          Requires = [ "shorts-browser.service" ];
          After = [
            "shorts-browser.service"
            "shorts-production.service"
          ];
        };
        Service = {
          Type = "oneshot";
          ExecStart = "${production}/bin/shorts-production recover-next";
          TimeoutStartSec = "125min";
          KillMode = "control-group";
          Nice = 10;
          WorkingDirectory = config.home.homeDirectory;
          Environment = [ "TZ=America/Sao_Paulo" ];
        };
      };
    };
    timers.shorts-production = {
      Unit.Description = "Three daily Shorts production slots in Sao Paulo time";
      Timer = {
        OnCalendar = "*-*-* 09,15,21:00:00 America/Sao_Paulo";
        Persistent = false;
        AccuracySec = "1min";
        Unit = "shorts-production.service";
      };
      Install.WantedBy = [ "timers.target" ];
    };

  };
}
