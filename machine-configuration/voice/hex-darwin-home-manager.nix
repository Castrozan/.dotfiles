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
  speechSettings = builtins.fromJSON (builtins.readFile ./hex-speech-settings.json);
  speechModel = speechSettings."transcription.model";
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

  home.file.".local/share/hex-agent-guide/SKILL.md".source = "${inputs.hex}/skills/hex/SKILL.md";

  home.activation.hexSettings = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    if [ -x /Applications/Hex.app/Contents/MacOS/hex ] && ${hexCommand} status --json >/dev/null 2>&1; then
      run ${hexCommand} settings set dictation_hotkey control+option+space
      run ${hexCommand} settings set history_retention off
      run ${hexCommand} settings set sound_effects false
      run ${hexCommand} settings set show_dock_icon false
      run ${hexCommand} settings set recording_audio_behavior do_nothing
      run ${hexCommand} settings set release_microphone_while_idle true
      run ${hexCommand} settings set capture.enabled false
      run ${hexCommand} model use ${speechModel} || run ${hexCommand} model install ${speechModel}
      run ${hexCommand} settings apply ${./hex-speech-settings.json}
      ${vocabularyCommands}
      # enable_on_launch requires listener_control, which Hex does not provide on macOS.
      run ${hexCommand} launch-at-login on
    else
      warnEcho "Hex is not responding. Open Hex, then rebuild to apply its privacy settings."
    fi
  '';
}
