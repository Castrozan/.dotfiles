{
  config,
  healthCheckLib,
  lib,
  pkgs,
  ...
}:
let
  switchbladeToggleChord = import ./switchblade-toggle-chord.nix;
  switchbladePackage = import ./switchblade-package.nix { inherit pkgs; };
  rebuildSafeLaunchAgentLibrary =
    import ../../../operating-system/launchd/rebuild-safe-launch-agent-library.nix
      { inherit config lib pkgs; };
  switchbladeLaunchdLabel = "com.dotfiles.switchblade";
  switchbladeConfigurationDirectory = "${config.home.homeDirectory}/.config/switchblade";
  userSettingsPath = "${switchbladeConfigurationDirectory}/overrides.tsv";
  applicationCommands = config.custom.switchblade.applicationCommands;
  extensionSlug = bundleIdentifier: lib.replaceStrings [ "." ] [ "-" ] (lib.toLower bundleIdentifier);
  applicationAliases = {
    gc = "/Applications/Google Chrome.app";
    calendar = "/System/Applications/Calendar.app";
    contacts = "/System/Applications/Contacts.app";
    weather = "/System/Applications/Weather.app";
    "script editor" = "/System/Applications/Utilities/Script Editor.app";
  };
  userSettingsSeed = pkgs.writeText "switchblade-overrides-seed.tsv" (
    lib.concatMapStrings (row: lib.concatStringsSep "\t" row + "\n") (
      [
        [ "# switchblade-overrides v2" ]
        [
          "K"
          switchbladeToggleChord.switchbladeShortcut
        ]
        [
          "MN"
          "0"
        ]
        [
          "U"
          "0"
        ]
        [
          "CS"
          "0"
        ]
        [
          "LP"
          "0"
        ]
        [
          "Q"
          "0"
        ]
        [
          "W"
          "1"
        ]
        [
          "IS"
          "0"
        ]
        [
          "H"
          "cmd:clipboard"
          "3"
          "9"
          "⌘⇧V"
        ]
      ]
      ++ lib.mapAttrsToList (_: command: [
        "X"
        "app:${command.bundlePath}"
      ]) applicationCommands
      ++ lib.mapAttrsToList (alias: bundlePath: [
        "A"
        alias
        "app:${bundlePath}"
      ]) applicationAliases
    )
  );
  extensionManifest =
    bundleIdentifier: command:
    (pkgs.formats.toml { }).generate "switchblade-${extensionSlug bundleIdentifier}.toml" {
      schema = 1;
      slug = extensionSlug bundleIdentifier;
      inherit (command) title;
      app = bundleIdentifier;
      commands = [
        {
          name = "open";
          inherit (command) title;
          argv = command.command;
        }
      ];
    };
in
{
  options.custom.switchblade.applicationCommands = lib.mkOption {
    type = lib.types.attrsOf (
      lib.types.submodule {
        options = {
          title = lib.mkOption { type = lib.types.str; };
          bundlePath = lib.mkOption { type = lib.types.str; };
          command = lib.mkOption { type = lib.types.listOf lib.types.str; };
        };
      }
    );
    default = { };
    description = "Applications switchblade opens with their own command instead of a new instance, keyed by bundle identifier.";
  };

  config = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin (
    lib.mkMerge [
      {
        targets.darwin = {
          copyApps.enable = false;
          linkApps.enable = true;
        };

        home = {
          packages = [ switchbladePackage ];
          activation = {
            seedSwitchbladeUserSettings =
              lib.hm.dag.entryBetween [ "setupLaunchAgents" ] [ "linkGeneration" ]
                ''
                  if [ ! -e ${lib.escapeShellArg userSettingsPath} ]; then
                    run install -D -m 0600 ${userSettingsSeed} ${lib.escapeShellArg userSettingsPath}
                  fi
                '';
            installSwitchbladeApplicationCommands =
              lib.hm.dag.entryBetween [ "setupLaunchAgents" ] [ "linkGeneration" ]
                (
                  lib.concatStrings (
                    lib.mapAttrsToList (bundleIdentifier: command: ''
                      run install -D -m 0644 ${extensionManifest bundleIdentifier command} ${lib.escapeShellArg "${switchbladeConfigurationDirectory}/extensions/${extensionSlug bundleIdentifier}/switchblade.toml"}
                    '') applicationCommands
                  )
                );
          };
        };

        healthCheck.probes = [
          (healthCheckLib.mkLaunchdProbe {
            name = "switchblade launcher";
            label = switchbladeLaunchdLabel;
          })
        ];
      }
      (rebuildSafeLaunchAgentLibrary.mkRebuildSafeLaunchAgent {
        name = "switchblade";
        label = switchbladeLaunchdLabel;
        package = switchbladePackage;
        executableName = "switchblade";
        restartWhenPackageChanges = true;
        applicationHoldsItsOwnPermissions = true;
        programArguments = [
          "--background"
          "--root"
          "${config.home.homeDirectory}/.dotfiles"
          "--root"
          config.home.homeDirectory
        ];
        serviceConfig = {
          KeepAlive = true;
          RunAtLoad = true;
          StandardOutPath = "/tmp/switchblade.log";
          StandardErrorPath = "/tmp/switchblade.log";
        };
      })
    ]
  );
}
