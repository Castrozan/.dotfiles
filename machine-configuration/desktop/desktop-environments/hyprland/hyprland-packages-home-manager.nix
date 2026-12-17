{ pkgs, inputs, ... }:
let
  hyprlandPkgs = inputs.hyprland.packages.${pkgs.stdenv.hostPlatform.system};
  inherit (hyprlandPkgs) xdg-desktop-portal-hyprland;
in
{
  imports = [ ./session/xwayland-with-auth.nix ];

  home = {
    packages =
      with pkgs;
      [
        xdg-desktop-portal
        xdg-desktop-portal-gtk

        wl-clipboard
        awww
        libnotify
        grim
        slurp
        wf-recorder
        cliphist
        hyprpicker
        hyprsunset
        jq
        yq-go
        wlogout
        polkit_gnome
        gnome-calculator
      ]
      ++ [
        xdg-desktop-portal-hyprland
      ];
  };
}
