{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
let
  hexCommand = lib.escapeShellArgs [
    (lib.getExe' pkgs.coreutils "timeout")
    "--kill-after=2s"
    "8s"
    "/Applications/Hex.app/Contents/MacOS/hex"
  ];
  sharedSettings = builtins.fromJSON (builtins.readFile ./hex-settings.json);
  speechModel = sharedSettings."transcription.model";
  vocabularyCommands = import ./hex-vocabulary-commands.nix { inherit lib hexCommand; };
  hexDictationNotifier = import ./hex-dictation-notifier-package.nix { inherit pkgs lib; };
in
{
  launchd.agents.hex-dictation-notifier = {
    enable = true;
    config = {
      ProgramArguments = [
        (lib.getExe hexDictationNotifier)
        "${config.home.homeDirectory}/Library/Application Support/hex/logs/live.ndjson"
      ];
      KeepAlive = true;
      RunAtLoad = true;
      StandardOutPath = "/tmp/hex-dictation-notifier.log";
      StandardErrorPath = "/tmp/hex-dictation-notifier.log";
    };
  };

  home = {
    file = {
      ".local/share/hex-agent-guide/SKILL.md".source = "${inputs.hex}/skills/hex/SKILL.md";
      ".local/share/hex-annotate-guide/SKILL.md".source = "${inputs.hex}/skills/hex-annotate/SKILL.md";
    };

    activation.hexSettings = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      if [ -x /Applications/Hex.app/Contents/MacOS/hex ] && ${hexCommand} status --json >/dev/null 2>&1; then
        run ${hexCommand} model use ${speechModel} || run ${hexCommand} model install ${speechModel}
        run ${hexCommand} settings apply ${./hex-settings.json}
        run ${hexCommand} settings apply ${./hex-darwin-settings.json}
        ${vocabularyCommands}
        # enable_on_launch requires listener_control, which Hex does not provide on macOS.
        run ${hexCommand} launch-at-login on
      else
        warnEcho "Hex is not responding. Open Hex, then rebuild to apply its settings."
      fi
    '';
  };

}
