{
  config,
  pkgs,
  unstable,
  ...
}:
{
  imports = [ ./health/health-home-manager.nix ];

  home.packages = [
    (pkgs.writeShellScriptBin "machine-status" ''
      export MACHINE_STATUS_OTEL_TUI=${unstable.otel-tui}/bin/otel-tui
      export MACHINE_STATUS_HEALTH=${config.healthCheck.command}
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/machine_status.py} "$@"
    '')
  ];
}
