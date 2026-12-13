{
  config,
  lib,
  pkgs,
  ...
}:
let
  retentionDays = 5;
  largestBuildOutputPerProject = "10GB";

  sweepRustBuildOutput = pkgs.writeShellScript "sweep-rust-build-output" ''
    export PATH="${
      lib.makeBinPath [
        pkgs.cargo
        pkgs.cargo-sweep
      ]
    }:$PATH"
    cargo-sweep sweep --recursive --time ${toString retentionDays} "$HOME"
    cargo-sweep sweep --recursive --maxsize ${largestBuildOutputPerProject} "$HOME"
  '';

  description = "Remove Rust build output unused for ${toString retentionDays} days or beyond ${largestBuildOutputPerProject} per project";
in
lib.mkMerge [
  { home.packages = [ pkgs.cargo-sweep ]; }

  (lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
    systemd.user.services.rust-build-output-retention = {
      Unit.Description = description;
      Service = {
        Type = "oneshot";
        Nice = 19;
        IOSchedulingClass = "idle";
        ExecStart = sweepRustBuildOutput;
      };
    };

    systemd.user.timers.rust-build-output-retention = {
      Unit.Description = "Sweep Rust build output daily";
      Timer = {
        OnCalendar = "daily";
        Persistent = true;
      };
      Install.WantedBy = [ "timers.target" ];
    };
  })

  (lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
    launchd.agents.rust-build-output-retention = {
      enable = true;
      config = {
        Label = "com.dotfiles.rust-build-output-retention";
        ProgramArguments = [ "${sweepRustBuildOutput}" ];
        RunAtLoad = false;
        ProcessType = "Background";
        LowPriorityIO = true;
        StartCalendarInterval = [
          {
            Hour = 4;
            Minute = 0;
          }
        ];
        StandardOutPath = "${config.home.homeDirectory}/Library/Logs/rust-build-output-retention.log";
        StandardErrorPath = "${config.home.homeDirectory}/Library/Logs/rust-build-output-retention.log";
      };
    };
  })
]
