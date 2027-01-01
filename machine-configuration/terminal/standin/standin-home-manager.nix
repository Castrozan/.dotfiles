{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
let
  inherit (pkgs.stdenv.hostPlatform) system;

  standin = inputs.standin.packages.${system}.default;

  release = inputs.blood-nix.legacyPackages.${system}.blood_0_0_30;
  linuxOnlyProgram =
    package:
    pkgs.callPackage package { blood = inputs.blood-nix.legacyPackages.${system}.blood_0_0_30; };

  bloodProgram =
    name:
    release.buildBloodPackage {
      pname = name;
      inherit (release) version;
      src = release.source;
      entry = "${name}.main";
      doCheck = false;
    };

  bgit = pkgs.callPackage ./bgit-package.nix {
    blood = release;
  };
  smear = pkgs.callPackage ./smear-package.nix {
    blood = release;
  };
in
{
  home.packages = [
    standin
    bgit
    smear
  ]
  ++ map bloodProgram [
    "bdu"
    "bfd"
    "bgrep"
    "bjq"
  ]
  ++ lib.optionals (system == "x86_64-linux") (
    map linuxOnlyProgram [
      ./brep-package.nix
      ./burl-package.nix
    ]
  )
  ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
    pkgs.ffmpeg
    (pkgs.callPackage ./gsed-package.nix { })
    (pkgs.callPackage ./regex-git-package.nix { })
  ];

  xdg.configFile."standin/config".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./config
  );

  programs.bash.bashrcExtra = ''
    [[ $PATH != "$HOME/.local/share/standin/bin:"* ]] && { shopt -q login_shell || [[ ":$PATH:" != *":$HOME/.local/share/standin/bin:"* ]]; } && export PATH="$HOME/.local/share/standin/bin:$PATH"
  '';

  home.activation.linkReplacedCommands = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
    run env PATH="${config.home.path}/bin:$PATH" ${standin}/bin/standin link || echo "standin could not link its commands, so the originals run" >&2
  '';
}
