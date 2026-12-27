{
  pkgs,
  config,
  ...
}:
let
  chromiumProfilePreferenceMerge =
    import ../chromium-profile-preferences/chromium-profile-preference-merge.nix
      {
        inherit pkgs;
      };

  chromeGlobalLauncher = import ./chrome-global-launcher.nix {
    inherit pkgs;
    workModeIsEnabled = config.custom.workMode.enable;
  };

  convergeChromeEntryPointsOnChromeGlobalScript = pkgs.liveCheckoutPath ./scripts/converge-chrome-entry-points-on-chrome-global.sh;
  chromeBundleIdentifier = "com.google.Chrome";
  retiredChromeGlobalLinkHandlerApplicationName = "Chrome Global Link Handler";

  inherit (chromeGlobalLauncher) chromeGlobalUserDataDirectoryRelativeToHome;

  profileIdentityOverridesFile = ./program-configuration/local-state-profile-identity-overrides.json;
  profileIdentities =
    (builtins.fromJSON (builtins.readFile profileIdentityOverridesFile)).profile.info_cache;

  mkChromeGlobalProfilePreferencesMerge =
    {
      preferencesOverridesJsonFile,
      sentinelBasename,
      targetFileRelativeToUserDataDirectory,
    }:
    chromiumProfilePreferenceMerge.mkChromiumProfilePreferenceMergeActivationScript {
      browserDisplayProcessName = "Google Chrome";
      browserUserDataDirectoryRelativeToHome = chromeGlobalUserDataDirectoryRelativeToHome;
      inherit preferencesOverridesJsonFile sentinelBasename targetFileRelativeToUserDataDirectory;
    };

  mkExistingChromeProfilePreferencesMerge =
    profileDirectoryName: preferencesOverridesJsonFile: sentinelBasename:
    let
      targetFileRelativeToUserDataDirectory = "${profileDirectoryName}/Preferences";
    in
    config.lib.dag.entryAfter [ "writeBoundary" ] ''
      if [ -f "$HOME/${chromeGlobalUserDataDirectoryRelativeToHome}/${targetFileRelativeToUserDataDirectory}" ]; then
        ${mkChromeGlobalProfilePreferencesMerge {
          inherit preferencesOverridesJsonFile sentinelBasename targetFileRelativeToUserDataDirectory;
        }}
      fi
    '';

  mkChromeProfilePreferencesNameMerge =
    profileDirectoryName: sentinelBasename:
    let
      profileIdentity = profileIdentities.${profileDirectoryName};
      preferencesOverridesJsonFile = pkgs.writeText "chrome-profile-name-overrides.json" (
        builtins.toJSON {
          profile = {
            inherit (profileIdentity) name;
            using_default_name = profileIdentity.is_using_default_name;
          };
        }
      );
    in
    mkExistingChromeProfilePreferencesMerge profileDirectoryName preferencesOverridesJsonFile
      sentinelBasename;
in
{
  imports = [ ./work-mode-option-home-manager.nix ];

  home = {
    packages = [
      chromeGlobalLauncher.chromeGlobalLauncherPackage
      chromeGlobalLauncher.chromePersonalProfileLauncherPackage
      chromeGlobalLauncher.chromeWorkProfileLauncherPackage
    ]
    ++ pkgs.lib.optional config.custom.workMode.enable chromeGlobalLauncher.workModePackage;

    activation = {
      mergeChromeGlobalProfilePreferences =
        config.lib.dag.entryAfter
          [
            "writeBoundary"
          ]
          (
            chromiumProfilePreferenceMerge.mkChromiumProfilePreferenceMergeActivationScript {
              browserDisplayProcessName = "Google Chrome";
              browserUserDataDirectoryRelativeToHome = chromeGlobalUserDataDirectoryRelativeToHome;
              preferencesOverridesJsonFile = ./program-configuration/preferences-overrides.json;
              sentinelBasename = "chrome-global-preferences-applied";
            }
          );

      applyChromeGlobalProfileIdentities = config.lib.dag.entryAfter [ "writeBoundary" ] ''
        chromeProfileRoot="$HOME/${chromeGlobalUserDataDirectoryRelativeToHome}"
        if [ -f "$chromeProfileRoot/Local State" ] &&
          [ -f "$chromeProfileRoot/${chromeGlobalLauncher.personalChromeProfileDirectoryName}/Preferences" ] &&
          [ -f "$chromeProfileRoot/${chromeGlobalLauncher.workChromeProfileDirectoryName}/Preferences" ]; then
          ${mkChromeGlobalProfilePreferencesMerge {
            preferencesOverridesJsonFile = profileIdentityOverridesFile;
            sentinelBasename = "chrome-global-profile-identities-applied";
            targetFileRelativeToUserDataDirectory = "Local State";
          }}
        fi
      '';

      applyChromeGlobalPersonalProfilePreferencesName = mkChromeProfilePreferencesNameMerge chromeGlobalLauncher.personalChromeProfileDirectoryName "chrome-global-personal-profile-preferences-name-applied";

      applyChromeGlobalWorkProfileDarkTheme =
        mkExistingChromeProfilePreferencesMerge chromeGlobalLauncher.workChromeProfileDirectoryName
          ./program-configuration/work-profile-theme-overrides.json
          "chrome-global-work-profile-theme-applied";

      applyChromeGlobalWorkProfilePreferencesName = mkChromeProfilePreferencesNameMerge chromeGlobalLauncher.workChromeProfileDirectoryName "chrome-global-work-profile-preferences-name-applied";

      convergeChromeEntryPointsOnChromeGlobal =
        config.lib.dag.entryAfter
          [
            "writeBoundary"
          ]
          ''
            ${pkgs.bash}/bin/bash ${convergeChromeEntryPointsOnChromeGlobalScript} \
              "$HOME/${chromeGlobalUserDataDirectoryRelativeToHome}" \
              "$HOME/Library/Application Support/Google/Chrome" \
              "Google Chrome" \
              "${pkgs.duti}/bin/duti" \
              "${chromeBundleIdentifier}" \
              "$HOME/Applications/${retiredChromeGlobalLinkHandlerApplicationName}.app" || echo "WARN: chrome-global entry-point convergence failed; a later rebuild retries." >&2
          '';
    };
  };
}
