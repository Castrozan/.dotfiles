{ pkgs, inputs }:
inputs.avatar.lib.prebuiltPackage {
  inherit pkgs;
  release = inputs."avatar-release-${pkgs.stdenv.hostPlatform.system}";
}
