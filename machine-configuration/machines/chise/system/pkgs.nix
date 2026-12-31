{
  pkgs,
  unstable,
  latest,
  ...
}:
{
  environment.systemPackages =
    with pkgs;
    [
      bash
      cacert
      deno
      docker
      ffmpeg
      (import ../../../browsers/chrome/browser-closing-when-unused-package.nix {
        inherit pkgs;
        browser = chromium;
      })
      gnumake
      imv
      just
      mpv
      p7zip
      playerctl
      pnpm
      sqlite
      usbutils
      wget
      wireguard-tools
      yarn
    ]
    ++ (with unstable; [
      cargo
      rustc
      rustPlatform.rustcSrc
      openssl.dev
      openssl
      alsa-lib.dev
      pkg-config
      terraform
    ])
    ++ (with latest; [
      brave
      gemini-cli
    ]);
}
