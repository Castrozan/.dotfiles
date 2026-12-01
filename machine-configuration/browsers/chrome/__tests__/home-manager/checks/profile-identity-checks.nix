{
  helpers,
  pkgs,
  lib,
  ...
}:
let
  inherit (helpers) mkEvalCheck;

  chromeGlobalLauncher = import ../../../chrome-global-launcher.nix { inherit pkgs; };

  profileIdentityOverrides = builtins.fromJSON (
    builtins.readFile ../../../program-configuration/local-state-profile-identity-overrides.json
  );

  personalProfileDirectoryName = chromeGlobalLauncher.personalChromeProfileDirectoryName;

  workProfileDirectoryName = chromeGlobalLauncher.workChromeProfileDirectoryName;

  personalProfileOverrides =
    profileIdentityOverrides.profile.info_cache.${personalProfileDirectoryName};

  workProfileOverrides = profileIdentityOverrides.profile.info_cache.${workProfileDirectoryName};

  identityOverridesKeyEveryLauncherProfileDirectory =
    lib.attrNames profileIdentityOverrides.profile.info_cache == (lib.sort builtins.lessThan [
      personalProfileDirectoryName
      workProfileDirectoryName
    ]);

  personalProfileDisplayName = "Personal";

  workProfileDisplayName = "Work";

  identityOverridesNameEachProfileWithDisplayName =
    personalProfileOverrides.name == personalProfileDisplayName
    && workProfileOverrides.name == workProfileDisplayName
    && !personalProfileOverrides.is_using_default_name
    && !workProfileOverrides.is_using_default_name;

  iconOverridesSetAvatarIcon = personalProfileOverrides ? avatar_icon;

  iconOverridesDisableGaiaPicture = !personalProfileOverrides.use_gaia_picture;

  chromeConfiguration = helpers.homeManagerTestConfigurationForDarwin [
    ../../../chrome-profile-launchers-home-manager.nix
  ];

  identityActivationIsWired =
    chromeConfiguration.home.activation ? applyChromeGlobalProfileIdentities;

  identityActivationData =
    chromeConfiguration.home.activation.applyChromeGlobalProfileIdentities.data;

  identityActivationTargetsLocalState = lib.hasInfix "Local State" identityActivationData;

  personalPreferencesNameActivationData =
    chromeConfiguration.home.activation.applyChromeGlobalPersonalProfilePreferencesName.data;

  workPreferencesNameActivationData =
    chromeConfiguration.home.activation.applyChromeGlobalWorkProfilePreferencesName.data;

  preferencesNameMergesTargetRestoredProfileDirectories =
    lib.hasInfix ''"${personalProfileDirectoryName}/Preferences"'' personalPreferencesNameActivationData
    && lib.hasInfix ''"${workProfileDirectoryName}/Preferences"'' workPreferencesNameActivationData;

  preferencesNameMergesRequireExistingPreferences =
    lib.hasInfix ''/${personalProfileDirectoryName}/Preferences" ]'' personalPreferencesNameActivationData
    && lib.hasInfix ''/${workProfileDirectoryName}/Preferences" ]'' workPreferencesNameActivationData;

  preferencesNameMergesAreRunningGuarded =
    lib.hasInfix "is running; preference merge deferred" personalPreferencesNameActivationData
    && lib.hasInfix "is running; preference merge deferred" workPreferencesNameActivationData;
in
{
  domain-desktop-chrome-profile-identity-overrides-key-launcher-profile-directories =
    mkEvalCheck "domain-desktop-chrome-profile-identity-overrides-key-launcher-profile-directories"
      identityOverridesKeyEveryLauncherProfileDirectory
      "the identity overrides must key exactly the personal and work profile directories the summon launchers open, so a renamed directory cannot leave Chrome caching identity under a directory that no longer exists";

  domain-desktop-chrome-profile-identity-overrides-name-profiles-with-display-names =
    mkEvalCheck "domain-desktop-chrome-profile-identity-overrides-name-profiles-with-display-names"
      identityOverridesNameEachProfileWithDisplayName
      "the personal and work profile directories must be named exactly Personal and Work with is_using_default_name false, so Chrome keeps those names instead of reverting to an account-derived name while the directories stay Profile 2 and Profile 1 (Chrome itself renders them as Lucas (Personal) and Lucas (Work))";

  domain-desktop-chrome-personal-profile-icon-overrides-set-avatar =
    mkEvalCheck "domain-desktop-chrome-personal-profile-icon-overrides-set-avatar"
      iconOverridesSetAvatarIcon
      "the identity overrides must set avatar_icon so the personal profile shows a distinctive built-in avatar instead of the default IDR_PROFILE_AVATAR_26 both profiles otherwise share";

  domain-desktop-chrome-personal-profile-icon-overrides-disable-gaia-picture =
    mkEvalCheck "domain-desktop-chrome-personal-profile-icon-overrides-disable-gaia-picture"
      iconOverridesDisableGaiaPicture
      "the identity overrides must set use_gaia_picture false so the chosen avatar_icon actually renders, because Chrome shows the Google account photo over avatar_icon whenever use_gaia_picture is true";

  domain-desktop-chrome-profile-identity-activation-wired =
    mkEvalCheck "domain-desktop-chrome-profile-identity-activation-wired" identityActivationIsWired
      "the applyChromeGlobalProfileIdentities activation must be wired so a rebuild merges profile names and the distinctive avatar into the profile info cache";

  domain-desktop-chrome-profile-preferences-name-merges-target-restored-directories =
    mkEvalCheck "domain-desktop-chrome-profile-preferences-name-merges-target-restored-directories"
      preferencesNameMergesTargetRestoredProfileDirectories
      "the personal and work Preferences name merges must target Profile 2/Preferences and Profile 1/Preferences, because the launchers open those restored directories and a merge aimed at Personal or Work would create a stray profile";

  domain-desktop-chrome-profile-preferences-name-merges-require-existing-preferences =
    mkEvalCheck "domain-desktop-chrome-profile-preferences-name-merges-require-existing-preferences"
      preferencesNameMergesRequireExistingPreferences
      "the personal and work Preferences name merges must skip unless the target Preferences file already exists, so a rebuild never creates a fresh profile directory";

  domain-desktop-chrome-profile-preferences-name-merges-are-running-guarded =
    mkEvalCheck "domain-desktop-chrome-profile-preferences-name-merges-are-running-guarded"
      preferencesNameMergesAreRunningGuarded
      "the personal and work Preferences name merges must defer while Google Chrome is running, so Chrome never overwrites or races the merged Preferences file";

  domain-desktop-chrome-profile-identity-activation-targets-local-state =
    mkEvalCheck "domain-desktop-chrome-profile-identity-activation-targets-local-state"
      identityActivationTargetsLocalState
      "the identity activation must target Local State, not Default/Preferences, because profile names, avatar and highlight color live in profile.info_cache in Local State and a Default/Preferences merge would silently no-op";
}
