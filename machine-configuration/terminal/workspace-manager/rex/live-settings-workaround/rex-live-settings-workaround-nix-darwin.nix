{
  config,
  lib,
  pkgs,
  ...
}:
let
  declaredSettings = config.system.defaults.CustomUserPreferences."com.superlogical.rex" or { };
  declaredSettingsFile = pkgs.writeText "rex-declared-settings.json" (
    builtins.toJSON declaredSettings
  );
  primaryUser = config.system.primaryUser;
  rexBundledCommandLine = "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex";
  pushChangedSettingsToRunningRex = pkgs.writeShellScript "push-changed-settings-to-running-rex" ''
    export PYTHONPATH=${../scripts}
    exec ${pkgs.python312}/bin/python3 ${./push_changed_settings_to_running_rex.py} "${rexBundledCommandLine}" ${declaredSettingsFile}
  '';
in
{
  system.activationScripts.preActivation.text = lib.mkIf (declaredSettings != { }) ''
    if [ -x "${rexBundledCommandLine}" ]; then
      launchctl asuser "$(id -u -- ${primaryUser})" sudo --user=${primaryUser} --set-home -- ${pushChangedSettingsToRunningRex} \
        || echo "warning: could not push changed settings to the running Rex app" >&2
    fi
  '';
}
