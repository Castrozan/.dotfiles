{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
let
  hostSettingsSecret = ../../../secrets/credentials/blooddesk-host-settings.age;
  blooddesk = import ./blooddesk-package.nix {
    inherit inputs pkgs;
    renderDevice = "/dev/dri/by-path/pci-0000:05:00.0-render";
  };
  hyprlandPackages = inputs.hyprland.packages.${pkgs.stdenv.hostPlatform.system};
  sharePicker = pkgs.writeShellScriptBin "share-picker-approving-blooddesk" ''
    export HYPRLAND_SHARE_PICKER=${hyprlandPackages.xdg-desktop-portal-hyprland}/bin/hyprland-share-picker
    exec ${pkgs.python312}/bin/python3 -P ${pkgs.liveCheckoutPath ./scripts/share_picker.py} "$@"
  '';
in
lib.mkIf (builtins.pathExists hostSettingsSecret) {
  home.packages = [
    blooddesk
    sharePicker
  ];

  age.secrets."credentials/blooddesk-host-settings" = {
    file = hostSettingsSecret;
    path = "${config.xdg.configHome}/blooddesk/config.ini";
  };

  systemd.user.services.blooddesk-host = {
    Unit = {
      Description = "BloodDesk screen sharing for the tailnet";
      After = [
        "graphical-session.target"
        "xdg-desktop-portal-hyprland.service"
        "agenix.service"
      ];
      PartOf = [ "graphical-session.target" ];
      ConditionEnvironment = "WAYLAND_DISPLAY";
      StartLimitIntervalSec = 0;
    };
    Service = {
      ExecStart = "${blooddesk}/bin/blooddesk host --fps 60";
      UnsetEnvironment = "HYPRLAND_INSTANCE_SIGNATURE";
      StandardOutput = "null";
      Restart = "always";
      RestartSec = 3;
    };
    Install.WantedBy = [ "graphical-session.target" ];
  };
}
