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

  release = inputs.blood-nix.legacyPackages.${system}.blood_0_0_26;

  bloodProgram =
    name:
    release.buildBloodPackage {
      pname = name;
      inherit (release) version;
      src = release.source;
      entry = "${name}.main";
      doCheck = false;
    };
in
{
  home.packages = [
    standin
  ]
  ++ map bloodProgram [
    "bdu"
    "bfd"
    "bgrep"
  ];

  xdg.configFile."standin/config".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./config
  );

  home.activation.linkReplacedCommands = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
    run ${standin}/bin/standin link || echo "standin could not link its commands, so the originals run" >&2
  '';
}
