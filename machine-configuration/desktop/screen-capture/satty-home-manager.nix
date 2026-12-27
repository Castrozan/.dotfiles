{ config, pkgs, ... }:
{
  home = {
    file.".config/satty".source = config.lib.file.mkOutOfStoreSymlink (
      pkgs.liveCheckoutPath ./program-configuration/satty
    );

    packages = [
      pkgs.satty
    ];
  };
}
