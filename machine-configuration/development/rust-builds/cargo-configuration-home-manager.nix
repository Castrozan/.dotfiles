{ lib, pkgs, ... }:
let
  cargoConfiguration = (pkgs.formats.toml { }).generate "cargo-config.toml" {
    target."cfg(target_os = \"linux\")".rustflags = [
      "-C"
      "link-arg=-fuse-ld=mold"
      "-C"
      "link-arg=-B${pkgs.mold}/bin/"
    ];
  };
in
lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
  home.file.".cargo/config.toml".source = cargoConfiguration;
}
