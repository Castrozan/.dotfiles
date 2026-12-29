{ pkgs }:
let
  version = "0.1.9-castrozan.1";
in
pkgs.runCommand "switchblade-${version}"
  {
    src = pkgs.fetchurl {
      url = "https://github.com/Castrozan/switchblade/releases/download/v${version}/Switchblade.app.tar.gz";
      sha256 = "552e6f856d9b54a2da295d88ad465bc1faf586db6abf89560d64ff5f14d48c37";
    };
  }
  ''
    mkdir -p "$out/Applications" "$out/bin"
    tar -xzf "$src" -C "$out/Applications"
    printf '#!/bin/sh\nexec "%s" "$@"\n' \
      "$out/Applications/Switchblade.app/Contents/MacOS/switchblade" > "$out/bin/switchblade"
    chmod +x "$out/bin/switchblade"
  ''
