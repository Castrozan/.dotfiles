{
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
  vocabularyCommands = import ./hex-vocabulary-commands.nix {
    inherit lib hexCommand;
    inherit (pkgs) runWhenChanged;
  };
in
{
  home = {
    packages = [
      (import ./start-while-space-held { inherit pkgs; })
      (pkgs.writeShellScriptBin "hex-dictation" ''
        exec ${pkgs.python312}/bin/python3 -I ${pkgs.liveCheckoutPath ./scripts/hex_dictation.py} "$@"
      '')
    ];
    file = {
      ".local/share/hex-agent-guide/SKILL.md".source = "${inputs.hex}/skills/hex/SKILL.md";
      ".local/share/hex-annotate-guide/SKILL.md".source = "${inputs.hex}/skills/hex-annotate/SKILL.md";
    };

    activation.hexSettings = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      if [ -x /Applications/Hex.app/Contents/MacOS/hex ] && ${hexCommand} status --json >/dev/null 2>&1; then
        run ${hexCommand} model use ${speechModel} || run ${hexCommand} model install ${speechModel}
        run ${hexCommand} settings apply ${pkgs.liveCheckoutPath ./hex-settings.json}
        run ${hexCommand} settings apply ${pkgs.liveCheckoutPath ./hex-darwin-settings.json}
        ${vocabularyCommands}
        # enable_on_launch requires listener_control, which Hex does not provide on macOS.
        run ${hexCommand} launch-at-login on
      elif [ ! -S "$HOME/.blood-hex/ctl.sock" ]; then
        warnEcho "Hex is not responding. Open Hex, then rebuild to apply its settings."
      fi
    '';
  };

}
