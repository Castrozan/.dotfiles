{ pkgs }:
let
  chromeGlobalUserDataDirectoryRelativeToHome = ".config/chrome-global";
  personalChromeProfileDirectoryName = "Profile 2";
  workChromeProfileDirectoryName = "Profile 1";

  chromeExperimentFlags = import ./chrome-experiment-flags.nix;

  chromeGlobalLauncherScript = ''
    exec /usr/bin/open --new -a "Google Chrome" --args \
      --user-data-dir="$HOME/${chromeGlobalUserDataDirectoryRelativeToHome}" \
      --enable-features=${pkgs.lib.concatStringsSep "," chromeExperimentFlags.enabledFeatures} \
      ${pkgs.lib.concatStringsSep " " chromeExperimentFlags.commandLineSwitches} \
      "$@"
  '';

  chromeGlobalLauncherPackage = pkgs.writeShellScriptBin "summon-chrome-global" chromeGlobalLauncherScript;

  chromePersonalProfileLauncherScript = ''
    exec ${chromeGlobalLauncherPackage}/bin/summon-chrome-global \
      --profile-directory="${personalChromeProfileDirectoryName}" \
      "$@"
  '';

  chromePersonalProfileLauncherPackage = pkgs.writeShellScriptBin "summon-chrome-personal-profile" chromePersonalProfileLauncherScript;

  chromeWorkProfileLauncherScript = ''
    exec ${chromeGlobalLauncherPackage}/bin/summon-chrome-global \
      --profile-directory="${workChromeProfileDirectoryName}" \
      "$@"
  '';

  chromeWorkProfileLauncherPackage = pkgs.writeShellScriptBin "summon-chrome-work-profile" chromeWorkProfileLauncherScript;
in
{
  inherit
    chromeGlobalUserDataDirectoryRelativeToHome
    personalChromeProfileDirectoryName
    workChromeProfileDirectoryName
    chromeGlobalLauncherScript
    chromePersonalProfileLauncherScript
    chromeWorkProfileLauncherScript
    chromeGlobalLauncherPackage
    chromePersonalProfileLauncherPackage
    chromeWorkProfileLauncherPackage
    ;
}
