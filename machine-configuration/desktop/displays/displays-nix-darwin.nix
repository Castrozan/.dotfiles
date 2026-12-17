{
  lib,
  pkgs,
  username,
  ...
}:
let
  configureAocDisplay = pkgs.writeShellScriptBin "configure-aoc-display" ''
    exec ${pkgs.python312}/bin/python3 ${./scripts/configure_aoc_display.py} "$@"
  '';
in
{
  environment.systemPackages = [ configureAocDisplay ];

  launchd.user.agents.aoc-display-profile.serviceConfig = {
    Label = "com.dotfiles.aoc-display-profile";
    ProgramArguments = [ "${configureAocDisplay}/bin/configure-aoc-display" ];
    RunAtLoad = true;
    StandardOutPath = "/tmp/aoc-display-profile.log";
    StandardErrorPath = "/tmp/aoc-display-profile.log";
  };

  system.activationScripts.postActivation.text = lib.mkAfter ''
    export USERNAME=${lib.escapeShellArg username}
    export TIMEOUT_BINARY_PATH=${lib.escapeShellArg "${pkgs.coreutils}/bin/timeout"}
    export AOC_OVERRIDE_SOURCE=${./aoc-q27g4-display-override.plist}
    export AOC_PROFILE_COMMAND=${configureAocDisplay}/bin/configure-aoc-display
    ${builtins.readFile ./scripts/configure-displays.sh}
  '';

  system.defaults.CustomUserPreferences."com.apple.CoreGraphics" = {
    DisplayUseForcedGray = 0;
    DisplayUseInvertedPolarity = 0;
  };
}
