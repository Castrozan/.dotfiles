{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "on" ''
      exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./obsidian/scripts/open-new-note} "$@"
    '')
  ];
}
