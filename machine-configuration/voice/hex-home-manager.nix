{
  config,
  inputs,
  pkgs,
  lib,
  ...
}:
let
  hexCommand = lib.escapeShellArgs [
    (lib.getExe' pkgs.coreutils "timeout")
    "--kill-after=2s"
    "8s"
    (lib.getExe config.programs.hex.package)
  ];
  vocabularyCommands = import ./hex-vocabulary-commands.nix { inherit lib hexCommand; };
  hexDictationNotifier = import ./hex-dictation-notifier-package.nix { inherit pkgs lib; };
in
{
  imports = [ inputs.hex.homeManagerModules.hex ];

  programs.hex = {
    enable = true;
    package = import ./hex-release-package.nix {
      inherit pkgs lib;
      hexSource = inputs.hex;
    };
    autostart = true;
    shortcut = "control+option+space";
    installModel = true;
    settings = (builtins.fromJSON (builtins.readFile ./hex-settings.json)) // {
      avoid_bluetooth_microphone = false;
    };
  };

  home = {
    file = {
      ".local/share/hex-agent-guide/SKILL.md".source = "${inputs.hex}/skills/hex/SKILL.md";
      ".local/share/hex-annotate-guide/SKILL.md".source = "${inputs.hex}/skills/hex-annotate/SKILL.md";
    };

    activation.hexVocabulary = lib.hm.dag.entryAfter [ "hexSettings" ] ''
      if ${hexCommand} status --json >/dev/null 2>&1; then
        ${vocabularyCommands}
      else
        warnEcho "Hex is not responding. Start Hex, then rebuild to apply its vocabulary."
      fi
    '';
  };

  systemd.user.services.hex.Service.Environment = [
    "GGML_VK_ALLOW_SYSMEM_FALLBACK=1"
  ];

  systemd.user.services.hex-dictation-notifier = {
    Unit = {
      Description = "Desktop notifications for Hex dictation";
      After = [
        "graphical-session.target"
        "hex.service"
      ];
      PartOf = [ "graphical-session.target" ];
    };
    Service = {
      ExecStart = "${lib.getExe hexDictationNotifier} ${config.xdg.dataHome}/hex/logs/live.ndjson";
      Restart = "on-failure";
      RestartSec = 5;
    };
    Install.WantedBy = [ "graphical-session.target" ];
  };

  xdg.configFile."hypr-host/input.conf".text = lib.mkAfter ''
    bindd = CTRL ALT, SPACE, HEX dictation, global, anomaly.hex:dictation-CTRL-ALT-space
    bindd = CTRL ALT, V, Paste last HEX dictation, global, anomaly.hex:paste-last-CTRL-ALT-v
    bindd = , F9, HEX annotate, global, anomaly.hex:capture
    bindd = ALT, A, HEX push-to-talk start, exec, ${config.programs.hex.package}/bin/hex dictation start
    bindrd = ALT, A, HEX push-to-talk stop, exec, ${config.programs.hex.package}/bin/hex dictation stop
  '';
}
