{
  pkgs,
  nodejs,
  inputs,
  muteAudio ? false,
}:
import "${inputs.opencli-jobs}/opencli-jobs.nix" {
  inherit pkgs nodejs muteAudio;
  browser =
    import ../../../../../../machine-configuration/browsers/chrome/chrome-for-testing-package.nix
      {
        inherit pkgs;
      };
}
