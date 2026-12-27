{ pkgs }:
pkgs.writeShellScript "look-up-missing-outputs" ''
  export PATH=${pkgs.nix}/bin:"$PATH"
  exec ${pkgs.python312}/bin/python3 ${./scripts/binary-cache-lookup/look_up_missing_outputs.py} "$@"
''
