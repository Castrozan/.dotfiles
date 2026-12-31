{
  pkgs,
  lib,
  latest,
  ...
}:
{
  imports = [ ../development/development-environments/uv/uv-home-manager.nix ];

  home.packages =
    with pkgs;
    [
      awscli2
      bash-completion
      (import ../development/development-environments/bun-package.nix { inherit latest; })
      dua
      duf
      dust
      eza
      fd
      fzf
      jq
      nix-output-monitor
      (import ../operating-system/package-management/system-rebuild/nh-package.nix { inherit pkgs; })
      nixd
      nodejs_22
      prettier
      obsidian
      shellcheck
      shfmt
      tree
      unzip
      (lib.lowPrio whisper-cpp)
      zip
    ]
    ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
      bat
      cargo
      curl
      delta
      docker-compose
      gnutar
      go
      kubectl
      mongosh
      postgresql
      ruff
      rustc
      latest.tailscale
      vim
      yamllint
    ];
}
