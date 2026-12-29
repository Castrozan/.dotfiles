{ pkgs, ... }:
let
  hexEdition = pkgs.writeShellScriptBin "hex-edition" ''
    exec ${pkgs.python312}/bin/python3 -I ${pkgs.liveCheckoutPath ./scripts/hex_edition.py} "$@"
  '';
in
{
  home.packages = [ hexEdition ];

  custom.switchblade.applicationCommands."anomaly.hex" = {
    title = "Blood Hex";
    bundlePath = "/Applications/Hex.app";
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
