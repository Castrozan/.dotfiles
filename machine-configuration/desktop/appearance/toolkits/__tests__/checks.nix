{ helpers, ... }:
let
  inherit (helpers) mkEvalCheck;
  cfg = helpers.homeManagerTestConfiguration [ ../toolkits-home-manager.nix ];
in
{
  domain-toolkit-themes-enabled = mkEvalCheck "domain-toolkit-themes-enabled" (
    cfg.gtk.enable && cfg.qt.enable
  ) "GTK and Qt theming should be enabled";

  domain-toolkit-dconf-settings = mkEvalCheck "domain-toolkit-dconf-settings" (
    cfg.dconf.settings."org/gnome/desktop/interface".color-scheme == "prefer-dark"
  ) "GTK applications should receive the configured color scheme";
}
