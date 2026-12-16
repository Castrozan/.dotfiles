{
  helpers,
  lib,
  pkgs,
  self,
  ...
}:
let
  inherit (helpers) mkEvalCheck;

  darwinFreeSpaceModule = import ../free-space-garbage-collection-nix-darwin.nix {
    inherit pkgs;
    config.nix.package = pkgs.nix;
  };
  darwinFreeSpaceDaemon = darwinFreeSpaceModule.launchd.daemons.nix-free-space-garbage-collection;
  darwinFreeSpaceArguments = darwinFreeSpaceDaemon.serviceConfig.ProgramArguments;
  sharedDarwinSystemImports =
    (import ../../../../machines/shared-darwin-system-nix-darwin.nix {
      inherit lib pkgs;
      username = "test-user";
    }).imports;

  cfg = helpers.homeManagerTestConfiguration [
    ../stale-symlink-cleanup-home-manager.nix
  ];

  hasActivation = name: builtins.hasAttr name cfg.home.activation;

  chiseConfiguration = self.nixosConfigurations.chise.config;
  freeSpaceService = chiseConfiguration.systemd.services.nix-free-space-garbage-collection;
  freeSpaceTimer = chiseConfiguration.systemd.timers.nix-free-space-garbage-collection;
  daemonMinimumFreeBytes = chiseConfiguration.nix.settings.min-free;
  daemonTargetFreeBytes = chiseConfiguration.nix.settings.max-free;
  serviceStart = freeSpaceService.serviceConfig.ExecStart;
  serviceArgument =
    name: lib.toInt (builtins.head (builtins.match ".*--${name} ([0-9]+).*" serviceStart));
  backgroundMinimumFreeBytes = serviceArgument "minimum-free-bytes";
  backgroundTargetFreeBytes = serviceArgument "target-free-bytes";
in
{
  domain-system-stale-symlink-cleanup =
    mkEvalCheck "domain-system-stale-symlink-cleanup"
      (
        cfg.systemd.user.timers ? stale-nix-store-symlink-cleanup
        && !(hasActivation "removeStaleNixStoreSymlinks")
      )
      "stale nix store symlink cleanup must run from its user timer, never inside home-manager activation where a slow scan delays or fails the rebuild";

  domain-system-nix-free-space-gc-replaces-calendar-gc =
    mkEvalCheck "domain-system-nix-free-space-gc-replaces-calendar-gc"
      (!chiseConfiguration.nix.gc.automatic && !(freeSpaceTimer.timerConfig ? OnCalendar))
      "nix garbage collection on chise must be triggered by free disk space, never by a calendar date";

  domain-system-nix-free-space-gc-daemon-thresholds =
    mkEvalCheck "domain-system-nix-free-space-gc-daemon-thresholds"
      (daemonMinimumFreeBytes > 0 && daemonTargetFreeBytes > daemonMinimumFreeBytes)
      "nix daemon min-free must be set and max-free must exceed it so a build still frees space when the disk is nearly full";

  domain-system-nix-free-space-gc-daemon-floor-below-background-thresholds =
    mkEvalCheck "domain-system-nix-free-space-gc-daemon-floor-below-background-thresholds"
      (
        daemonTargetFreeBytes < backgroundMinimumFreeBytes
        && backgroundTargetFreeBytes > backgroundMinimumFreeBytes
      )
      "the nix daemon floor must sit below the background collection thresholds so builds never block on garbage collection the timer owns";

  domain-system-nix-free-space-gc-keeps-rollback-generations =
    mkEvalCheck "domain-system-nix-free-space-gc-keeps-rollback-generations"
      (lib.hasInfix "--kept-generations 5" serviceStart)
      "the free space collection must keep the newest generations of every profile so rollback stays possible";

  domain-system-nix-free-space-gc-polls-while-idle =
    mkEvalCheck "domain-system-nix-free-space-gc-polls-while-idle"
      (
        builtins.elem "timers.target" freeSpaceTimer.wantedBy
        && freeSpaceTimer.timerConfig ? OnUnitActiveSec
      )
      "the free space check must run periodically so collection also happens when no build runs";

  domain-system-nix-free-space-gc-runs-on-darwin =
    mkEvalCheck "domain-system-nix-free-space-gc-runs-on-darwin"
      (
        builtins.elem ../free-space-garbage-collection-nix-darwin.nix sharedDarwinSystemImports
        && !darwinFreeSpaceModule.nix.gc.automatic
        && darwinFreeSpaceDaemon.serviceConfig.StartInterval > 0
        && builtins.elem pkgs.lsof darwinFreeSpaceDaemon.path
        && lib.hasInfix "--kept-generations 5" (lib.concatStringsSep " " darwinFreeSpaceArguments)
        && lib.hasInfix "--home-root /Users" (lib.concatStringsSep " " darwinFreeSpaceArguments)
        && darwinFreeSpaceModule.nix.settings.min-free == daemonMinimumFreeBytes
      )
      "every darwin machine must prune old generations and collect store garbage by free space from a periodic launchd daemon, with the same policy as chise, or the store grows until the disk fills; the daemon PATH must carry lsof because darwin Nix finds the runtime roots of running processes only through it";
}
