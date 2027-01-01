{ pkgs }:
let
  version = "0.1.10-castrozan.2";
in
pkgs.runCommand "switchblade-${version}"
  {
    src = pkgs.fetchurl {
      url = "https://github.com/Castrozan/switchblade/releases/download/v${version}/Switchblade.app.tar.gz";
      sha256 = "f5e4b69aec121ced6bfdfeaccc4ae2a5204855b45e354a726eaefe1b59c95ef6";
    };
  }
  ''
    mkdir -p "$out/Applications" "$out/bin"
    tar -xzf "$src" -C "$out/Applications"
    printf '#!/bin/sh\nexec "%s" "$@"\n' \
      "$out/Applications/Switchblade.app/Contents/MacOS/switchblade" > "$out/bin/switchblade"
    chmod +x "$out/bin/switchblade"
  ''
