{ pkgs }:
let
  version = "0.1.10-castrozan.1";
in
pkgs.runCommand "switchblade-${version}"
  {
    src = pkgs.fetchurl {
      url = "https://github.com/Castrozan/switchblade/releases/download/v${version}/Switchblade.app.tar.gz";
      sha256 = "88f1e41f714df41a0190e8eb16d7432c2d4c14722284760b5f0f1ce727fe8074";
    };
  }
  ''
    mkdir -p "$out/Applications" "$out/bin"
    tar -xzf "$src" -C "$out/Applications"
    printf '#!/bin/sh\nexec "%s" "$@"\n' \
      "$out/Applications/Switchblade.app/Contents/MacOS/switchblade" > "$out/bin/switchblade"
    chmod +x "$out/bin/switchblade"
  ''
