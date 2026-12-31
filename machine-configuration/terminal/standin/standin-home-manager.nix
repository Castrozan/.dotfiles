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

  release = inputs.blood-nix.legacyPackages.${system}.blood_0_0_28;

  bloodProgram =
    name:
    release.buildBloodPackage {
      pname = name;
      inherit (release) version;
      src = release.source;
      entry = "${name}.main";
      doCheck = false;
    };

  smear = pkgs.callPackage ./smear-package.nix {
    blood = inputs.blood-nix.legacyPackages.${system}.blood_0_0_25;
  };
in
{
  home.packages = [
    standin
    smear
  ]
  ++ map bloodProgram [
    "bdu"
    "bfd"
    "bgrep"
    "bjq"
  ]
  ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
    pkgs.ffmpeg
    (pkgs.callPackage ./gsed-package.nix { })
  ];

  xdg.configFile."standin/config".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./config
  );

  programs.bash.bashrcExtra = ''
    [[ ":$PATH:" != *":$HOME/.local/share/standin/bin:"* ]] && export PATH="$HOME/.local/share/standin/bin:$PATH"
  '';

  home.activation.linkReplacedCommands = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
    run ${standin}/bin/standin link || echo "standin could not link its commands, so the originals run" >&2
  '';
}
