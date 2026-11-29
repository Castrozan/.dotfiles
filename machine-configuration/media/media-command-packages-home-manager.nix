{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "on" (builtins.readFile ./obsidian/scripts/open-new-note))
  ];
}
