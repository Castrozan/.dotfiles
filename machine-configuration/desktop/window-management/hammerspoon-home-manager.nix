{
  config,
  inputs,
  lib,
  ...
}:
{
  imports = [ inputs.hammerspoon.homeManagerModules.default ];

  home.activation.hideMenuBarItems = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    if [ "$(/usr/bin/defaults read com.apple.TextInputMenu visible 2>/dev/null || true)" != 0 ]; then
      run /usr/bin/defaults write com.apple.TextInputMenu visible -bool false
      run /usr/bin/defaults write com.apple.TextInputMenuAgent "NSStatusItem VisibleCC Item-0" -bool false
      run /usr/bin/killall -u "$USER" TextInputMenuAgent 2>/dev/null || true
    fi
    if [ -x /opt/homebrew/bin/hs ] && /usr/bin/pgrep -u "$USER" -x Hammerspoon >/dev/null; then
      run /opt/homebrew/bin/hs -q -t 5 ${./scripts/hide-menu-bar-items.lua} || warnEcho "Could not apply menu bar settings through Hammerspoon."
    fi
  '';

  programs.hammerspoon = {
    chromeProfileName = "Lucas";
    personalChromeLaunchCommand = "summon-chrome-personal-profile";
    workChromeLaunchCommand = "summon-chrome-work-profile";
    homeAssistantBinaryDirectory = "/etc/profiles/per-user/${config.home.username}/bin";
  };
}
