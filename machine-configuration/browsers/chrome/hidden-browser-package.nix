{ pkgs, chromePackage }:
if pkgs.stdenv.hostPlatform.isDarwin then
  import ./browser-closing-when-unused-package.nix {
    inherit pkgs;
    browser = import ./chrome-for-testing-package.nix { inherit pkgs; };
  }
else
  chromePackage
