{
  pkgs,
  workModeIsEnabled ? false,
}:
let
  chromeGlobalUserDataDirectoryRelativeToHome = ".config/chrome-global";
  personalChromeProfileDirectoryName = "Profile 2";
  workChromeProfileDirectoryName = "Profile 1";

  chromeExperimentFlags = import ./chrome-experiment-flags.nix;

  chromeGlobalLauncherScript = ''
    exec /usr/bin/open --new -a "/Applications/Google Chrome.app" --args \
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

  workModePackage = pkgs.writeShellScriptBin "work-mode" ''
    exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/work-mode.sh} "$@"
  '';

  requireWorkMode = pkgs.lib.optionalString workModeIsEnabled ''
    ${workModePackage}/bin/work-mode require || exit 1
  '';

  chromeWorkProfileLauncherScript = ''
    ${requireWorkMode}exec ${chromeGlobalLauncherPackage}/bin/summon-chrome-global \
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
    workModePackage
    ;
}
