{ config, pkgs, ... }:
let
  wallpaperProcessPattern = "'(^|/)mpvpaper( |$)'";
  vesktopProcessPattern = "'[V]esktop/resources/app[.]asar'";
  impastoThemeManager = "${config.xdg.configHome}/quickshell/impasto/scripts/theme_manager.py";
in
{
  imports = [ ../../../gaming/max-map/max-map-home-manager.nix ];

  maxMap = {
    applications = {
      chrome = {
        running = "pgrep -x chrome";
        stop = "pkill -x chrome";
        start = "hyprctl dispatch exec google-chrome-stable";
      };
      discord = {
        running = "pgrep -f ${vesktopProcessPattern}";
        stop = "pkill -f ${vesktopProcessPattern}";
        start = "hyprctl dispatch exec vesktop";
      };
      hex = {
        running = "systemctl --user is-active --quiet hex.service";
        stop = "systemctl --user stop hex.service";
        start = "systemctl --user start hex.service";
      };
      grok-bot = {
        running = "pgrep -x grok-bot";
        stop = "pkill -x grok-bot";
        start = "hyprctl dispatch exec grok-bot";
      };
      wallpaper = {
        running = "pgrep -f ${wallpaperProcessPattern}";
        stop = "pkill -KILL -f ${wallpaperProcessPattern}";
        start = "PATH=${pkgs.mpvpaper}/bin:$PATH ${impastoThemeManager} restore";
      };
    };

    optimizations.dell-g-mode = {
      active = "sudo -n game-shift status";
      enable = "sudo -n game-shift on";
      disable = "sudo -n game-shift off";
    };
  };
}
