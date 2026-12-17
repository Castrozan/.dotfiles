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
      chromium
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
      gcc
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
