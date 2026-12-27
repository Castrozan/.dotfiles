{ pkgs }:
let
  version = "4.0.0-beta.6";
  sha256 = "dee5045a32b963a0c820477c970feae0dc41e990e5e0767884f58d519d9148a9";
in
pkgs.runCommand "blood-hex-${version}"
  {
    nativeBuildInputs = [ pkgs._7zz ];
    src = pkgs.fetchurl {
      url = "https://anoma.ly/release/hex/files/${sha256}/Hex.dmg";
      inherit sha256;
    };
  }
  ''
    7zz x -snld "$src"
    mkdir -p "$out/Applications"
    cp -R Hex.app "$out/Applications/Blood Hex.app"
  ''
