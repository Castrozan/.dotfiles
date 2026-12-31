{ inputs, pkgs, ... }:
let
  hexEdition = pkgs.writeShellScriptBin "hex-edition" ''
    exec ${pkgs.python312}/bin/python3 -I ${pkgs.liveCheckoutPath ./scripts/hex_edition.py} "$@"
  '';
in
{
  home = {
    packages = [
      (import ./start-while-space-held { inherit pkgs; })
      (pkgs.writeShellScriptBin "hex-dictation" ''
        exec ${pkgs.python312}/bin/python3 -I ${pkgs.liveCheckoutPath ./scripts/hex_dictation.py} "$@"
      '')
      hexEdition
    ];
    file = {
      ".local/share/hex-agent-guide/SKILL.md".source = "${inputs.hex}/skills/hex/SKILL.md";
      ".local/share/hex-annotate-guide/SKILL.md".source = "${inputs.hex}/skills/hex-annotate/SKILL.md";
    };
  };

  custom.switchblade.applicationCommands."anomaly.hex" = {
    title = "Blood Hex";
    bundlePath = "/Applications/Blood Hex.app";
    command = [
      "/usr/bin/open"
      "-n"
      "/Applications/Blood Hex.app"
    ];
  };

  launchd.agents.hex-edition = {
    enable = true;
    config = {
      Label = "com.dotfiles.hex-edition";
      ProgramArguments = [
        "${hexEdition}/bin/hex-edition"
        "start"
      ];
      RunAtLoad = true;
      StandardOutPath = "/tmp/hex-edition.log";
      StandardErrorPath = "/tmp/hex-edition.log";
    };
  };
}
