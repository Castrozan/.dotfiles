{ config, ... }:
{
  imports = [ ../../tools/neovim/neovim-home-manager.nix ];

  neovimConfiguration = {
    wallpaperThemeDirectory = "${config.home.homeDirectory}/.config/hypr-theme/current";
    obsidianWorkspaceName = "Zanoni";
    obsidianVaultDirectory = "${config.home.homeDirectory}/vault";
  };
}
