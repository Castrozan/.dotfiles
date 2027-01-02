{
  latest,
  lib,
  pkgs,
  username,
  ...
}:
{
  imports = [
    ../terminal/shell/bash/bash-nix-darwin.nix
    ../operating-system/resource-monitoring/observability/machine-status-nix-darwin.nix
    ../desktop/applications/grok-bot/grok-bot-nix-darwin.nix
    ../voice/blood-hex-nix-darwin.nix
    ../media/avatar/avatar-call-devices-nix-darwin.nix
    ../media/video-download/video-download-system.nix
    ../operating-system/package-management/homebrew-undeclared-package-cleanup-nix-darwin.nix
    ../operating-system/memory-guard/memory-guard-nix-darwin.nix
    ../operating-system/storage-maintenance/nix-store/free-space-garbage-collection-nix-darwin.nix
    ../security/certificate-trust/apple-certificate-bundle-distrust-nix-darwin.nix
    ../security/privilege-escalation/sudo-nix-darwin.nix
    ../browsers/brave/brave-update-policy-nix-darwin.nix
    ../browsers/chrome/chrome-package-nix-darwin.nix
    ../browsers/chrome/chrome-update-policy-nix-darwin.nix
    ../../agent-harness/harnesses/claude-code/settings/remove-claude-managed-settings-nix-darwin.nix
    ../desktop/displays/displays-nix-darwin.nix
    ../desktop/finder/finder-nix-darwin.nix
    ../desktop/applications/spotlight/spotlight-nix-darwin.nix
    ../desktop/window-management/macos-window-manager-nix-darwin.nix
    ../network/ipv6/ipv6-link-local-nix-darwin.nix
    ../desktop/input/keyboard-shortcuts/symbolic-hotkeys-nix-darwin.nix
    ../desktop/applications/quit-windowless-applications/quit-windowless-applications-nix-darwin.nix
    ../desktop/apple-background-agents/disable-unused-apple-background-agents-nix-darwin.nix
    ../desktop/window-management/workspace-window-switcher/workspace-window-switcher-nix-darwin.nix
    ../operating-system/package-management/system-rebuild/rebuild-nix-darwin.nix
    ../operating-system/package-management/system-rebuild/skip-unchanged-activation-nix-darwin.nix
    ../operating-system/package-management/system-rebuild/interactive-priority-nix-darwin.nix
    ../../repository/verification/tooling/python-interpreter-nix-darwin.nix
    ../desktop/input/karabiner/karabiner-nix-darwin.nix
    ../terminal/workspace-manager/rex/rex-nix-darwin.nix
    ../terminal/workspace-manager/rex/live-settings-workaround/rex-live-settings-workaround-nix-darwin.nix
  ];
  users.users.${username} = {
    name = username;
    home = "/Users/${username}";
    shell = pkgs.bashInteractive;
  };

  system = {
    primaryUser = username;
    stateVersion = 6;
    keyboard.enableKeyMapping = true;
    defaults = {
      ".GlobalPreferences"."com.apple.mouse.scaling" = 5.0;
      CustomUserPreferences = {
        ".GlobalPreferences".AppleActionOnDoubleClick = "None";
        ".GlobalPreferences".AppleMenuBarVisibleInFullscreen = false;
        ".GlobalPreferences"."com.apple.scrollwheel.scaling" = -1;
        "com.apple.driver.AppleBluetoothMultitouch.mouse"."MouseMomentumScroll" = false;
        "com.apple.AppleMultitouchMouse"."MouseMomentumScroll" = false;
        "com.apple.AppleMultitouchTrackpad"."TrackpadFourFingerPinchGesture" = 0;
        "com.apple.AppleMultitouchTrackpad"."TrackpadFiveFingerPinchGesture" = 0;
        "com.apple.driver.AppleBluetoothMultitouch.trackpad"."TrackpadFourFingerPinchGesture" = 0;
        "com.apple.driver.AppleBluetoothMultitouch.trackpad"."TrackpadFiveFingerPinchGesture" = 0;
        "com.apple.HIToolbox" = {
          AppleEnabledInputSources = [
            {
              "Bundle ID" = "com.apple.CharacterPaletteIM";
              InputSourceKind = "Non Keyboard Input Method";
            }
            {
              InputSourceKind = "Keyboard Layout";
              "KeyboardLayout ID" = -22000;
              "KeyboardLayout Name" = "Brazilian ABNT2 Fixed";
            }
          ];
          AppleSelectedInputSources = [
            {
              InputSourceKind = "Keyboard Layout";
              "KeyboardLayout ID" = -22000;
              "KeyboardLayout Name" = "Brazilian ABNT2 Fixed";
            }
          ];
        };
      };
      NSGlobalDomain = {
        InitialKeyRepeat = 15;
        KeyRepeat = 2;
        NSAutomaticWindowAnimationsEnabled = false;
        NSWindowResizeTime = 0.001;
        _HIHideMenuBar = true;
        "com.apple.swipescrolldirection" = false;
        "com.apple.trackpad.forceClick" = false;
        "com.apple.trackpad.scaling" = 0.5;
      };
      dock = {
        autohide = true;
        autohide-delay = 1000.0;
        autohide-time-modifier = 0.0;
        expose-animation-duration = 0.1;
        show-recents = false;
        tilesize = 48;
        minimize-to-application = true;
        mru-spaces = false;
        orientation = "bottom";
        mineffect = "genie";
        magnification = false;
        launchanim = false;
        wvous-tl-corner = 1;
        wvous-tr-corner = 1;
        wvous-bl-corner = 1;
        wvous-br-corner = 14;
      };
    };
  };

  launchd.user.agents.quit-finder-on-login = {
    serviceConfig = {
      Label = "com.dotfiles.quit-finder-on-login";
      ProgramArguments = [
        "/usr/bin/osascript"
        "-e"
        "tell application \"Finder\" to quit"
      ];
      RunAtLoad = true;
      LaunchOnlyOnce = true;
    };
  };

  launchd.user.agents.itsycal-menu-bar-calendar-on-login = {
    serviceConfig = {
      Label = "com.dotfiles.itsycal-menu-bar-calendar-on-login";
      ProgramArguments = [
        "/usr/bin/open"
        "-a"
        "Itsycal"
      ];
      RunAtLoad = true;
      LaunchOnlyOnce = true;
    };
  };

  services.openssh.enable = true;
  services.tailscale = {
    enable = true;
    package = latest.tailscale;
  };
  homebrew = {
    enable = true;
    onActivation.cleanup = "none";
    casks = [
      "betterdisplay"
      "brave-browser"
      "claude"
      "dbeaver-community"
      "docker-desktop"
      "hammerspoon"
      "itsycal"
      "obsidian"
      "visual-studio-code"
    ];
  };

  system.activationScripts.power.text = lib.mkAfter ''
    echo "configuring pmset for both battery and AC..." >&2
    pmset -b sleep 0 displaysleep 0 disksleep 0 standby 0 autopoweroff 0 hibernatemode 0
    pmset -c sleep 0 displaysleep 0 disksleep 0 standby 0 autopoweroff 0 hibernatemode 0
    pmset -a disablesleep 1
  '';

  system.activationScripts.postActivation.text = lib.mkAfter ''
    configuredPrimaryUserShell=/run/current-system/sw/bin/bash
    currentPrimaryUserShell=$(${pkgs.coreutils}/bin/timeout 5 /usr/bin/dscl . -read ${lib.escapeShellArg "/Users/${username}"} UserShell | /usr/bin/awk '{print $2}')
    if [ "$currentPrimaryUserShell" != "$configuredPrimaryUserShell" ]; then
      echo "setting primary user shell to $configuredPrimaryUserShell..." >&2
      ${pkgs.coreutils}/bin/timeout 5 /usr/bin/dscl . -create ${lib.escapeShellArg "/Users/${username}"} UserShell "$configuredPrimaryUserShell"
    fi
  '';

  system.defaults.screensaver = {
    askForPassword = false;
    askForPasswordDelay = 0;
  };

  system.defaults.CustomUserPreferences."com.apple.screensaver".idleTime = 0;

  nix.daemonProcessType = "Interactive";

  nix.settings = {
    max-jobs = 2;
    cores = 2;
    trusted-users = [
      "root"
      username
    ];
    experimental-features = [
      "nix-command"
      "flakes"
    ];
  };

  nixpkgs = {
    config.allowUnfree = true;
    hostPlatform = "aarch64-darwin";
  };
}
