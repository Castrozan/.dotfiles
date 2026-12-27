{ pkgs, lib, ... }:
let
  selectedTheme = import ../selected-theme.nix;

  themeColorsToml = selectedTheme.colorsToml;

  themeIsLight = selectedTheme.isLight;

  selectedWallpaperPath = selectedTheme.wallpaperPath;

  removeHashFromColor = color: lib.removePrefix "#" color;

  macosAppearanceScript = import ./macos-appearance-script.nix {
    inherit
      lib
      themeColorsToml
      themeIsLight
      selectedWallpaperPath
      removeHashFromColor
      ;
    timeoutBinaryPath = "${pkgs.coreutils}/bin/timeout";
  };
in
{
  home = {
    file = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
      ".config/hypr-theme/current/theme/colors.toml".source = selectedTheme.colorsTomlPath;
      ".config/hypr-theme/current/theme.name".text = selectedTheme.name;
    };

    packages = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin [
      (pkgs.writeShellScriptBin "apply-macos-theme-appearance" macosAppearanceScript)
      (import ../color-generation/package.nix {
        inherit pkgs;
        binName = "theme-colors-from-wallpaper";
      })
      (import ../color-generation/regeneration-command-package.nix {
        inherit pkgs;
      })
    ];
  };
}
