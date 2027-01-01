{
  latest,
  lib,
  pkgs,
  ...
}:
let
  pinnedChromeVersion = "159.0.8154.108";
  chromePackage =
    if lib.versionOlder latest.google-chrome.version pinnedChromeVersion then
      latest.google-chrome.overrideAttrs {
        version = pinnedChromeVersion;
        src = pkgs.fetchurl {
          url = "https://dl.google.com/release2/chrome/adyw427vpw4om2faimd5t6gauaxq_${pinnedChromeVersion}/GoogleChrome-${pinnedChromeVersion}.dmg";
          hash = "sha256-r/+o0NhztiNrHWDdy7ON+EgLjbvLNsqBCxjXbgLcLvQ=";
        };
      }
    else
      latest.google-chrome;
in
{
  environment.systemPackages = [ chromePackage ];

  system.activationScripts.applications.text = lib.mkForce "";

  system.activationScripts.postActivation.text = lib.mkAfter ''
    ${pkgs.coreutils}/bin/ln -sfnT "${chromePackage}/Applications/Google Chrome.app" "/Applications/Google Chrome.app"
  '';
}
