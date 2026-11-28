{
  lib,
  username,
  pkgs,
  inputs,
  ...
}:
let
  switcherSource = inputs.workspace-window-switcher.outPath;
  compileRecipe = switcherSource + "/compile.sh";
  swiftDaemonSourcesDirectory = pkgs.symlinkJoin {
    name = "workspace-window-switcher-daemon-swift-sources";
    paths = [
      (switcherSource + "/swift-sources")
      (switcherSource + "/command-sockets")
    ];
  };
  swiftDaemonBinaryPath = "/usr/local/bin/workspace-window-switcher-daemon";
in
{
  system.activationScripts.postActivation.text = lib.mkAfter ''
    export SWIFT_BINARY_PATH=${lib.escapeShellArg swiftDaemonBinaryPath}
    export SWIFT_SOURCES_DIR=${swiftDaemonSourcesDirectory}
    export OWNER_USERNAME=${lib.escapeShellArg username}
    export SWIFT_COMPILE_RECIPE_HASH=${builtins.hashFile "sha256" compileRecipe}
    ${builtins.readFile compileRecipe}
  '';

  launchd.user.agents.workspace-window-switcher = {
    serviceConfig = {
      Label = "com.dotfiles.workspace-window-switcher";
      ProgramArguments = [ swiftDaemonBinaryPath ];
      KeepAlive = true;
      RunAtLoad = true;
      StandardOutPath = "/tmp/workspace-switcher.log";
      StandardErrorPath = "/tmp/workspace-switcher.log";
    };
  };
}
