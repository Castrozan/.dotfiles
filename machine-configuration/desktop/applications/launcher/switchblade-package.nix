{ pkgs }:
let
  version = "0.1.42-castrozan.1";
in
pkgs.runCommand "switchblade-${version}"
  {
    src = pkgs.fetchurl {
      url = "https://github.com/Castrozan/switchblade/releases/download/v${version}/Switchblade.app.tar.gz";
      sha256 = "ec3d9f83cbd1aa28fca9aa3270b43bb1a4eb092d12d2e9b2a164d65ced08924d";
    };
  }
  ''
    mkdir -p "$out/Applications" "$out/bin"
    tar -xzf "$src" -C "$out/Applications"
    printf '#!/bin/sh\nexec "%s" "$@"\n' \
      "$out/Applications/Switchblade.app/Contents/MacOS/switchblade" > "$out/bin/switchblade"
    chmod +x "$out/bin/switchblade"
  ''
