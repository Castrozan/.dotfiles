{ lib, pkgs, ... }:
let
  bloodHex = import ./blood-hex-package.nix { inherit pkgs; };
in
{
  system.activationScripts.postActivation.text = lib.mkAfter ''
    ${pkgs.coreutils}/bin/ln -sfnT "${bloodHex}/Applications/Blood Hex.app" "/Applications/Blood Hex.app"
  '';
}
