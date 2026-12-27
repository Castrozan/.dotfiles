{ pkgs }:
pkgs.writeShellScript "run-with-local-submodules" ''
  export PATH="$PATH":${pkgs.git}/bin
  exec ${pkgs.python312}/bin/python3 ${./scripts/local-submodule-fetch/run_with_local_submodules.py} "$@"
''
