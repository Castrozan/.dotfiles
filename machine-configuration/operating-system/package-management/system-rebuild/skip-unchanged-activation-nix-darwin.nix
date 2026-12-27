{
  config,
  lib,
  pkgs,
  ...
}:
let
  stateDirectory = "/var/db/dotfiles-activation";
  primaryUser = lib.escapeShellArg config.system.primaryUser;
  asPrimaryUser = ''launchctl asuser "$(id -u -- ${primaryUser})" sudo --user=${primaryUser} --'';
  homebrewPrefix = config.homebrew.prefix;
  runAtInteractivePriority = "${pkgs.python312}/bin/python3 ${./scripts/interactive-priority}/run_at_interactive_priority.py";
  startOfHomeManagerActivation = ''launchctl asuser "$(id -u ${primaryUser})" sudo -u ${primaryUser} --set-home'';

  runOnlyWhenChanged =
    name: observedState: script:
    script
    // {
      text = pkgs.runWhenChanged {
        inherit name observedState stateDirectory;
        inherit (script) text;
      };
    };

  runInOneUserSession =
    script:
    script
    // {
      text = ''
        ${runAtInteractivePriority} ${asPrimaryUser} /bin/bash ${
          pkgs.writeText "user-defaults" ("set -e\n" + lib.replaceStrings [ "${asPrimaryUser} " ] [ "" ] script.text)
        }
      '';
    };

  activateHomeManagerAtInteractivePriority =
    script:
    assert lib.assertMsg (lib.hasInfix startOfHomeManagerActivation script.text)
      "Home Manager's nix-darwin module no longer activates with: ${startOfHomeManagerActivation}";
    script
    // {
      text =
        lib.replaceStrings
          [ startOfHomeManagerActivation ]
          [ "${runAtInteractivePriority} ${startOfHomeManagerActivation}" ]
          script.text;
    };
in
{
  options.system.activationScripts = lib.mkOption {
    apply =
      scripts:
      scripts
      // {
        users = runOnlyWhenChanged "users" "/usr/bin/sw_vers -buildVersion" scripts.users;
        homebrew =
          runOnlyWhenChanged "homebrew"
            "ls ${homebrewPrefix}/Cellar ${homebrewPrefix}/Caskroom ${homebrewPrefix}/Library/Taps"
            scripts.homebrew;
        userDefaults = runInOneUserSession scripts.userDefaults;
        postActivation = activateHomeManagerAtInteractivePriority scripts.postActivation;
      };
  };
}
