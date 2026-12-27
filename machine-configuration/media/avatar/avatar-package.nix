{ pkgs, inputs }:
let
  inherit (pkgs.stdenv.hostPlatform) isDarwin system;
in
if isDarwin then
  inputs.avatar.packages.${system}.avatar
else
  inputs.avatar.lib.prebuiltPackage {
    inherit pkgs;
    release = inputs."avatar-release-${system}";
  }
