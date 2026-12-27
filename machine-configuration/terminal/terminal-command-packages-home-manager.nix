{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "nix" ''
      exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./shell/bash/scripts/nix-memory-capped-wrapper.sh} "$@"
    '')
  ];
}
