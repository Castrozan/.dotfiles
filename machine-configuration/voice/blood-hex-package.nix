{ pkgs }:
let
  version = "4.0.0-beta.5";
  sha256 = "1727351b5d789d4cb14dab3d6f9961b6ec3435ffe73f5eae2b0ded538500f1c6";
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
