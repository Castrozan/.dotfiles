{ pkgs, unstable, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "dotfiles-observe" ''
      export DOTFILES_OBSERVE_OTEL_TUI=${unstable.otel-tui}/bin/otel-tui
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/observe_cli.py} "$@"
    '')
  ];
}
