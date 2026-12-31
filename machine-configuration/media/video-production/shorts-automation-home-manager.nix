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
  channel =
    settings:
    pkgs.writeText "shorts-production-config.json" (
      builtins.toJSON (
        {
          timezone = "America/Sao_Paulo";
          publisher = "youtube-studio";
          browser_profile = "shorts";
          browser_profile_id = "prof_474a744f";
          paid_image_generation = false;
          provider_overage = false;
        }
        // settings
      )
    );
  explainerStage = goal: {
    goal = "${directory}/${goal}";
    model = "claude-opus-5-6";
    effort = "high";
    needs = [ ];
  };
  configuration = channel {
    channel_id = "UC6Vso0wnLrqyf60Nn-rrpfw";
    channel_handle = "@realslimshady1375";
    hours = [
      9
      15
      21
    ];
    factual = true;
    minimum_seconds = 20;
    fps = 30;
    stages = [ (explainerStage "goal.txt") ];
    recovery_stages = [ (explainerStage "recovery-goal.txt") ];
  };
  deadpanStages = [
    {
      goal = "${directory}/channels/goals/idea.txt";
      model = "claude-opus-5-6";
      effort = "medium";
      needs = [ ];
    }
    {
      goal = "${directory}/channels/goals/build.txt";
      model = "claude-sonnet-5-6";
      effort = "medium";
      needs = [ "script.json" ];
    }
    {
      goal = "${directory}/channels/goals/publish.txt";
      model = "claude-sonnet-5-6";
      effort = "medium";
      needs = [ "verification.json" ];
    }
  ];
  deadpanConfiguration = channel {
    channel_id = "UCLiKtOUCPXvhhV1CdFGcv0w";
    channel_handle = "@DeadpanHousehold";
    hours = [ 12 ];
    factual = false;
    minimum_seconds = 12;
    fps = 60;
    stages = deadpanStages;
    recovery_stages = deadpanStages;
  };
  sketchConfiguration = channel {
    channel_id = "UCbt-A7P5xYQmeLCPN6vwzIw";
    channel_handle = "@OneSnackTooFar";
    hours = [ 18 ];
    factual = false;
    minimum_seconds = 12;
    fps = 30;
    stages = deadpanStages;
    recovery_stages = deadpanStages;
  };
  polyHaven =
    path: hash:
    pkgs.fetchurl {
      url = "https://dl.polyhaven.org/file/ph-assets/${path}";
      inherit hash;
    };
  deadpanAssets = pkgs.linkFarm "shorts-deadpan-assets" (
    import ./shorts-deadpan-assets.nix polyHaven
  );
  sketchAssets = pkgs.linkFarm "shorts-sketch-assets" (import ./shorts-sketch-assets.nix polyHaven);
  narrate = pkgs.writeShellScriptBin "shorts-narrate" ''
    export LD_LIBRARY_PATH=${
      lib.makeLibraryPath [
        pkgs.stdenv.cc.cc.lib
        pkgs.zlib
      ]
    }:/run/opengl-driver/lib
    export CUDA_HOME="$HOME/.local/share/caramel-2/.venv/lib/python3.12/site-packages/nvidia/cuda_runtime"
    exec "$HOME/.local/share/caramel-2/.venv/bin/python" ${directory}/channels/voice/narrate.py "$@"
  '';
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
  production = productionCommand configuration "";
  deadpanProduction = productionCommand deadpanConfiguration ''
    export SHORTS_STATE_DIRECTORY="$HOME/clawde/shorts-deadpan"
    export SHORTS_CHANNEL=${directory}/channels/deadpan
    export SHORTS_ASSETS=${deadpanAssets}
    export SHORTS_REFERENCE_BANK="$HOME/clawde/shorts-deadpan/reference-bank"
  '';
  deadpanCommand = pkgs.writeShellScriptBin "shorts-deadpan" ''
    exec ${deadpanProduction}/bin/shorts-production "$@"
  '';
  sketchProduction = productionCommand sketchConfiguration ''
    export SHORTS_STATE_DIRECTORY="$HOME/clawde/shorts-sketch"
    export SHORTS_CHANNEL=${directory}/channels/sketch
    export SHORTS_ASSETS=${sketchAssets}
    export SHORTS_REFERENCE_BANK="$HOME/clawde/shorts-deadpan/reference-bank"
  '';
  sketchCommand = pkgs.writeShellScriptBin "shorts-sketch" ''
    exec ${sketchProduction}/bin/shorts-production "$@"
  '';
  productionCommand =
    configuration: environment:
    pkgs.writeShellScriptBin "shorts-production" ''
      ${nativeBuildEnvironment}
      export PATH=${
        lib.makeBinPath (
          [
            browser
            speech
            narrate
            pkgs.ffmpeg
            videoDownload
            pkgs.git
            pkgs.bash
          ]
          ++ lib.optionals pkgs.stdenv.isLinux [ pkgs.systemd ]
        )
      }:"${config.home.profileDirectory}/bin:$PATH"
      export PATH="$(dirname "$(readlink -f "$0")"):$PATH"
      export SHORTS_CLAUDE=${config.claude.unwrappedPackage}/bin/claude
      export SHORTS_OPENCLI=${opencli.command}/bin/opencli
      export SHORTS_GOAL_PROMPT=${directory}/goal.txt
      export SHORTS_CONFIGURATION=${configuration}
      export SHORTS_RUNBOOK=${directory}/RUNBOOK.md
      export SHORTS_PUBLISHING=${directory}/PUBLISHING.md
      export SHORTS_LOCK="$HOME/clawde/shorts/production.lock"
      ${environment}
      export SHORTS_RECOVERY_GOAL=${directory}/recovery-goal.txt
      exec ${pkgs.python312}/bin/python3 ${directory}/scripts/shorts_production.py "$@"
    '';
in
{
  home.packages = [
    production
    deadpanCommand
    sketchCommand
    narrate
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
          PartOf = [
            "shorts-production.service"
            "shorts-deadpan.service"
            "shorts-sketch.service"
          ];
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
      shorts-deadpan = {
        Unit = {
          Description = "Write, film and publish one Deadpan Household Short";
          Requires = [ "shorts-browser.service" ];
          After = [
            "shorts-browser.service"
            "shorts-production.service"
          ];
        };
        Service = {
          Type = "oneshot";
          ExecStart = "${deadpanProduction}/bin/shorts-production run";
          TimeoutStartSec = "125min";
          KillMode = "control-group";
          Nice = 10;
          WorkingDirectory = config.home.homeDirectory;
          Environment = [ "TZ=America/Sao_Paulo" ];
        };
      };
      shorts-sketch = {
        Unit = {
          Description = "Write, film and publish one One Snack Too Far Short";
          Requires = [ "shorts-browser.service" ];
          After = [
            "shorts-browser.service"
            "shorts-production.service"
          ];
        };
        Service = {
          Type = "oneshot";
          ExecStart = "${sketchProduction}/bin/shorts-production run";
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
    timers.shorts-deadpan = {
      Unit.Description = "One daily Deadpan Household slot at noon in Sao Paulo time";
      Timer = {
        OnCalendar = "*-*-* 12:00:00 America/Sao_Paulo";
        Persistent = false;
        AccuracySec = "1min";
        Unit = "shorts-deadpan.service";
      };
      Install.WantedBy = [ "timers.target" ];
    };
    timers.shorts-sketch = {
      Unit.Description = "One daily One Snack Too Far slot at 18:00 in Sao Paulo time";
      Timer = {
        OnCalendar = "*-*-* 18:00:00 America/Sao_Paulo";
        Persistent = false;
        AccuracySec = "1min";
        Unit = "shorts-sketch.service";
      };
      Install.WantedBy = [ "timers.target" ];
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
