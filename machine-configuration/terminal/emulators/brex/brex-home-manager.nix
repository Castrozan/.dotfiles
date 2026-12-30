{
  config,
  pkgs,
  ...
}:
let
  brex = import ./brex-package.nix { inherit pkgs; };
in
{
  home.packages = [ brex ];

  xdg.configFile = {
    "brex/settings.toml".source = config.lib.file.mkOutOfStoreSymlink (
      pkgs.liveCheckoutPath ./settings.toml
    );
    "omarchy/current/theme".source =
      config.lib.file.mkOutOfStoreSymlink "${config.xdg.configHome}/hypr-theme/current/theme";
  };
}
