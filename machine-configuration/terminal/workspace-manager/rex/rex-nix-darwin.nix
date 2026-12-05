{
  config,
  lib,
  pkgs,
  ...
}:
let
  privateDiskImagePinPath = ../../../../private-configuration/terminal/workspace-manager/rex/rex-disk-image.nix;
  rexApplicationInstaller = ./scripts/ensure_rex_application.py;
in
lib.mkIf (builtins.pathExists privateDiskImagePinPath) (
  let
    diskImagePin = import privateDiskImagePinPath;
    rexDiskImage = pkgs.fetchurl { inherit (diskImagePin) url sha256; };
  in
  {
    system.defaults.CustomUserPreferences."com.superlogical.rex" = {
      "Workspace.terminalFontPointSize" = 18.0;
      "rex.developer-mode-enabled" = true;
      "Workspace.experiments.isAdvancedAppearanceEnabled" = true;
      "Workspace.usesAdvancedCustomization" = true;
      "Workspace.windowTransparencyPercent" = 30.0;
      "Workspace.windowBlurPercent" = 0.0;
      "Workspace.usesPaneGlass" = true;
      "Workspace.interfaceStyle" = "modern";
      "Workspace.usesInactiveWindowStyles" = false;
      "Workspace.playsProgramActivitySounds" = false;
      "rex.client.remoteControl" = true;
    };

    system.activationScripts.postActivation.text = ''
      ${pkgs.python312}/bin/python3 ${rexApplicationInstaller} ${diskImagePin.build} ${rexDiskImage} ${config.system.primaryUser} || exit 1
    '';
  }
)
