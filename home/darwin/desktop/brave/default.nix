{
  pkgs,
  config,
  ...
}:
let
  chromiumProfilePreferenceMerge = import ../chromium-preferences/profile-preference-merge.nix {
    inherit pkgs;
  };
in
{
  home.activation.mergeBraveDefaultProfilePreferences =
    config.lib.dag.entryAfter
      [
        "writeBoundary"
      ]
      (
        chromiumProfilePreferenceMerge.mkChromiumProfilePreferenceMergeActivationScript {
          browserDisplayProcessName = "Brave Browser";
          browserUserDataDirectoryRelativeToHome = "Library/Application Support/BraveSoftware/Brave-Browser";
          preferencesOverridesJsonFile = ./preferences-overrides.json;
          sentinelBasename = "brave-preferences-applied";
        }
      );
}
