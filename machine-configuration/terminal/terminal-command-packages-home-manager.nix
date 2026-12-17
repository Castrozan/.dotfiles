{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "nix" (
      builtins.readFile ./shell/bash/scripts/nix-memory-capped-wrapper.sh
    ))
  ];
}
