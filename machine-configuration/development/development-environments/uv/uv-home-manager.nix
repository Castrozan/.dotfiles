{
  config,
  lib,
  pkgs,
  isNixOS,
  ...
}:
{
  home.packages = [ pkgs.uv ];

  xdg.configFile."uv/uv.toml" = lib.mkIf isNixOS {
    source = config.lib.file.mkOutOfStoreSymlink (pkgs.liveCheckoutPath ./uv.toml);
  };
}
