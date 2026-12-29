{ pkgs }:
let
  version = "0.1.9-castrozan.1";
in
pkgs.runCommand "switchblade-${version}"
  {
    src = pkgs.fetchurl {
      url = "https://github.com/Castrozan/switchblade/releases/download/${version}/Switchblade.app.tar.gz";
      sha256 = "0000000000000000000000000000000000000000000000000000000000000000";
    };
  }
  ''
    mkdir -p "$out/Applications" "$out/bin"
    tar -xzf "$src" -C "$out/Applications"
    printf '#!/bin/sh\nexec "%s" "$@"\n' \
      "$out/Applications/Switchblade.app/Contents/MacOS/switchblade" > "$out/bin/switchblade"
    chmod +x "$out/bin/switchblade"
  ''
