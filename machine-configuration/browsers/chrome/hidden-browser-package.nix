{ pkgs, chromePackage }:
if pkgs.stdenv.hostPlatform.isDarwin then
  import ./chrome-for-testing-package.nix { inherit pkgs; }
else
  chromePackage
