{
  config,
  lib,
  pkgs,
  ...
}:
let
  unusedDays = 5;
  largestSizePerProject = "10GB";
  largestSizeGigabytesPerBuildOutput = 25;

  privacyProtectedDarwinHomeDirectoryNames = [
    "Desktop"
    "Documents"
    "Downloads"
    "Library"
    "Movies"
    "Music"
    "Pictures"
    "Public"
  ];

  sweepRustBuildOutput = pkgs.writeShellScript "sweep-rust-build-output" ''
    export PATH="${
      lib.makeBinPath [
        pkgs.cargo
        pkgs.cargo-sweep
        pkgs.python312
        pkgs.coreutils
      ]
    }:$PATH"
    exec ${pkgs.bash}/bin/bash ${./scripts}/sweep-rust-build-output.sh \
      ${toString unusedDays} ${largestSizePerProject} ${toString largestSizeGigabytesPerBuildOutput} \
      ${lib.optionalString pkgs.stdenv.hostPlatform.isDarwin (
        lib.concatStringsSep " " privacyProtectedDarwinHomeDirectoryNames
      )}
  '';

  description = "Remove Rust build output unused for ${toString unusedDays} days or beyond its size ceiling";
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
