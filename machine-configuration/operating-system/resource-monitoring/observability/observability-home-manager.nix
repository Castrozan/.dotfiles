{
  config,
  pkgs,
  unstable,
  ...
}:
{
  imports = [ ./health/health-home-manager.nix ];

  home.packages = [
    (pkgs.writeShellScriptBin "dotfiles-observe" ''
      export DOTFILES_OBSERVE_OTEL_TUI=${unstable.otel-tui}/bin/otel-tui
      export DOTFILES_OBSERVE_HEALTH=${config.healthCheck.command}
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/observe_cli.py} "$@"
    '')
  ];
}
