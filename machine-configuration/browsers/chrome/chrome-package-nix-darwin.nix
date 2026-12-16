{
  latest,
  lib,
  pkgs,
  ...
}:
let
  chromePackage = latest.google-chrome.overrideAttrs (finalAttrs: {
    version = "159.0.8154.108";
    src = pkgs.fetchurl {
      url = "https://dl.google.com/release2/chrome/adyw427vpw4om2faimd5t6gauaxq_${finalAttrs.version}/GoogleChrome-${finalAttrs.version}.dmg";
      hash = "sha256-r/+o0NhztiNrHWDdy7ON+EgLjbvLNsqBCxjXbgLcLvQ=";
    };
  });
in
{
  environment.systemPackages = [ chromePackage ];

  system.activationScripts.postActivation.text = lib.mkAfter ''
    ${pkgs.coreutils}/bin/ln -sfnT "${chromePackage}/Applications/Google Chrome.app" "/Applications/Google Chrome.app"
  '';
}
