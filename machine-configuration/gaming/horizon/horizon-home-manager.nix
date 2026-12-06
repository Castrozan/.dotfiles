{ pkgs, lib, ... }:
let
  version = "0.2.109-mirror.4";
  launcherArchive = pkgs.fetchzip {
    url = "https://dl.playhorizon.dev/launcher%40${version}/horizon-launcher-linux-x86_64.tar.gz";
    stripRoot = false;
    hash = "sha256-RZ3Q2B5r17TGHBZG9j4UTMNuXYKefHYk/YLuOgPtu6g=";
  };
  launcherWindowLibraries = [
    pkgs.libxkbcommon
    pkgs.libxcb
  ];
  launcherIcons = pkgs.runCommand "horizon-launcher-icons-${version}" { } ''
    HOME=$TMPDIR XDG_DATA_HOME=$TMPDIR/share ${pkgs.stdenv.cc.bintools.dynamicLinker} \
      --library-path ${lib.makeLibraryPath launcherWindowLibraries} \
      ${launcherArchive}/horizon-launcher desktop-entry
    mkdir -p $out/share
    cp -r $TMPDIR/share/icons $out/share/icons
  '';
  launcherDesktopItem = pkgs.makeDesktopItem {
    name = "horizon-launcher";
    desktopName = "Horizon";
    genericName = "Game launcher";
    comment = "Install, prepare and play Horizon, Minecraft: Java Edition 26.3 rewritten in Rust";
    exec = "horizon-launcher";
    icon = "horizon";
    categories = [ "Game" ];
    startupWMClass = "horizon-launcher";
  };
in
{
  home.packages = [
    (pkgs.buildFHSEnv {
      pname = "horizon-launcher";
      inherit version;
      runScript = "${launcherArchive}/horizon-launcher";
      profile = ''
        export HORIZON_LAUNCHER_NO_SELF_UPDATE=1
        export HORIZON_LAUNCHER_DESKTOP_EXEC=horizon-launcher
      '';
      targetPkgs =
        fhsPackages:
        launcherWindowLibraries
        ++ [
          fhsPackages.alsa-lib
          fhsPackages.systemd
          fhsPackages.vulkan-loader
          fhsPackages.wayland
          fhsPackages.libGL
          fhsPackages.libdecor
          fhsPackages.libx11
          fhsPackages.libxcursor
          fhsPackages.libxrandr
          fhsPackages.libxi
          fhsPackages.zlib
          fhsPackages.python3
          fhsPackages.gcc
          fhsPackages.pkg-config
          fhsPackages.alsa-lib.dev
          fhsPackages.systemd.dev
        ];
      extraInstallCommands = ''
        install -Dm444 ${launcherDesktopItem}/share/applications/horizon-launcher.desktop $out/share/applications/horizon-launcher.desktop
        cp -r ${launcherIcons}/share/icons $out/share/icons
      '';
    })
  ];
}
