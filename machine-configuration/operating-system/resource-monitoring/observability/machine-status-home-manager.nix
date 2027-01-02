{
  hostname,
  lib,
  pkgs,
  unstable,
  ...
}:
let
  privateReportPath =
    ../../../../private-configuration
    + "/operating-system/resource-monitoring/observability/health-report-home-manager.nix";
  dotfilesSection = section: [
    "${pkgs.python312}/bin/python3"
    (pkgs.liveCheckoutPath ./scripts/dotfiles_report_sections.py)
    section
  ];
in
{
  imports = [
    ../../../../tools/machine-status/nix/home-manager.nix
  ]
  ++ lib.optional (builtins.pathExists privateReportPath) privateReportPath;

  programs.machine-status = {
    machineName = hostname;
    jobPrefix = "com.dotfiles.";
    traceViewer = unstable.otel-tui;
    reportSections = [
      {
        title = "Latest rebuild";
        command = dotfilesSection "rebuild";
      }
    ]
    ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
      {
        title = "Latest host samples";
        command = dotfilesSection "samples";
      }
      {
        title = "Commands killed to save memory";
        command = dotfilesSection "memory-guard";
      }
    ];
  };
}
