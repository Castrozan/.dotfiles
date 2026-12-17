{ pkgs, ... }:
{
  imports = [ ./session/xwayland-with-auth.nix ];

  home = {
    packages = with pkgs; [
      wl-clipboard
      awww
      libnotify
      grim
      slurp
      wf-recorder
      cliphist
      hyprpicker
      hyprsunset
      yq-go
      wlogout
      polkit_gnome
      gnome-calculator
    ];
  };
}
