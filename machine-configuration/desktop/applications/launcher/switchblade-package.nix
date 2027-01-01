{ pkgs }:
let
  version = "0.1.40-castrozan.1";
in
pkgs.runCommand "switchblade-${version}"
  {
    src = pkgs.fetchurl {
      url = "https://github.com/Castrozan/switchblade/releases/download/v${version}/Switchblade.app.tar.gz";
      sha256 = "99630929b15e68892311292f68860fdc8a10425a0950c0301bfa49742e6406dd";
    };
  }
  ''
    mkdir -p "$out/Applications" "$out/bin"
    tar -xzf "$src" -C "$out/Applications"
    printf '#!/bin/sh\nexec "%s" "$@"\n' \
      "$out/Applications/Switchblade.app/Contents/MacOS/switchblade" > "$out/bin/switchblade"
    chmod +x "$out/bin/switchblade"
  ''
