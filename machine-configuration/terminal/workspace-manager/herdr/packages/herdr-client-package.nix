{
  pkgs,
  herdrPackage,
}:
let
  selector = pkgs.writeShellApplication {
    name = "select-herdr-client";
    runtimeInputs = [
      pkgs.lsof
      pkgs.nix
      pkgs.python3
    ];
    text = ''
      exec python3 ${pkgs.liveCheckoutPath ../scripts/select-herdr-client.py} "$@"
    '';
  };
  package = pkgs.writeShellApplication {
    name = "herdr";
    runtimeInputs = [ selector ];
    text = ''
      set -- ${herdrPackage}/bin/herdr "$@"
      exec ${pkgs.bash}/bin/bash -euo pipefail ${pkgs.liveCheckoutPath ../scripts/run-herdr-client.sh} "$@"
    '';
  };
in
{
  inherit package selector;
}
