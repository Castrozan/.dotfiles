{
  config,
  lib,
  pkgs,
  ...
}:
let
  applyMenuBarVisibility = pkgs.replaceVars ./scripts/apply-menu-bar-visibility.lua {
    menuBarVisibility = builtins.toJSON {
      "Show menu bar background" = false;
      controlcenter-siri-id = false;
      controlcenter-spotlight-id = false;
      controlcenter-wifi-id = true;
      controlcenter-bluetooth-id = false;
      controlcenter-battery-id = true;
      controlcenter-focus-id = false;
      controlcenter-screenMirroring-id = "Show When Active";
      controlcenter-display-id = "Show When Active";
      controlcenter-sound-id = false;
      controlcenter-nowPlaying-id = "Show When Active";
      controlcenter-userSwitcher-id = false;
      controlcenter-timeMachine-id = false;
      controlcenter-vpn-id = false;
      controlcenter-weather-id = false;
      AeroSpace = false;
      Claude = false;
      "Codex Computer Use" = false;
      dcagenttrayicon = false;
      Docker = false;
      FortiTray = false;
      "Grok Bot" = false;
      Hammerspoon = true;
      Hex = false;
      Itsycal = true;
      Karabiner-Console-User-Server = false;
      Maccy = false;
      OBS = false;
      Rex = false;
      "Rex Server" = false;
      SentinelAgent = false;
      Switchblade = false;
      WezTerm = false;
    };
  };
in
{
  imports = [ ../../../tools/hammerspoon/hammerspoon-home-manager.nix ];

  home.activation.applyMenuBarVisibility = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    if [ "$(/usr/bin/defaults read com.apple.TextInputMenu visible 2>/dev/null || true)" != 0 ] ||
       [ "$(/usr/bin/defaults read com.apple.TextInputMenuAgent "NSStatusItem VisibleCC Item-0" 2>/dev/null || true)" != 0 ]; then
      run /usr/bin/defaults write com.apple.TextInputMenu visible -bool false
      run /usr/bin/defaults write com.apple.TextInputMenuAgent "NSStatusItem VisibleCC Item-0" -bool false
      run /usr/bin/killall -u "$USER" TextInputMenuAgent 2>/dev/null || true
    fi
    if [ -x /opt/homebrew/bin/hs ] && /usr/bin/pgrep -u "$USER" -x Hammerspoon >/dev/null; then
      run /opt/homebrew/bin/hs -q -t 5 ${applyMenuBarVisibility} || warnEcho "Could not apply menu bar settings through Hammerspoon."
    fi
  '';

  programs.hammerspoon = {
    chromeProfileName = "Lucas";
    personalChromeLaunchCommand = "summon-chrome-personal-profile";
    workChromeLaunchCommand = "summon-chrome-work-profile";
    homeAssistantBinaryDirectory = "/etc/profiles/per-user/${config.home.username}/bin";
  };
}
