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
      awscli2
      bash
      bash-completion
      bats
      (import ../../../development/development-environments/bun-package.nix { inherit latest; })
      (import ../../../operating-system/resource-monitoring/btop-package.nix { inherit pkgs; })
      cacert
      curl
      deno
      docker
      dua
      duf
      dust
      eza
      fd
      ffmpeg

      fzf
      gh
      git
      chromium
      google-chrome
      gnumake
      imv
      jq
      just
      mpv
      nix-output-monitor
      (import ../../../operating-system/package-management/system-rebuild/nh-package.nix {
        inherit pkgs;
      })
      nixd
      nodejs_22
      prettier
      obsidian
      p7zip
      playerctl
      pnpm
      shellcheck
      shfmt
      sqlite
      tree
      unzip
      usbutils
      uv
      vesktop
      wget
      whisper-cpp
      wireguard-tools
      wl-clipboard
      yazi
      yarn
      zip
      zoxide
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
