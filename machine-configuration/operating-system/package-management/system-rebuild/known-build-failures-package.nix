{ pkgs }:
pkgs.writeShellScript "refuse-known-build-failures" ''
  export PATH=${pkgs.nix}/bin:"$PATH"
  exec ${pkgs.python312}/bin/python3 ${./scripts/known-build-failures/known_build_failures.py} \
    /var/lib/dotfiles/known-build-failures "$@"
''
