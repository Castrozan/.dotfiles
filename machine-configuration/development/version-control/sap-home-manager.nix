{ inputs, pkgs, ... }:
let
  release = inputs.blood-nix.legacyPackages.${pkgs.stdenv.hostPlatform.system}.blood_0_0_30;
in
{
  home.packages = [
    (release.buildBloodPackage {
      pname = "git-sap";
      version = "0.1.0";
      src = inputs.sap;
      entry = "sap.main";
      binName = "git-sap";
      doCheck = false;
    })
  ];
}
