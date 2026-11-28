{ pkgs, inputs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "karabiner-status" ''
      exec ${pkgs.python312}/bin/python3 ${inputs.karabiner-recovery}/status/scripts/karabiner-status "$@"
    '')
  ];
}
