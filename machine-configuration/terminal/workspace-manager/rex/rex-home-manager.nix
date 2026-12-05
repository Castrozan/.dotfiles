{ pkgs, lib, ... }:
let
  rexBundledCommandLine = "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex";
  rexCommandLine = pkgs.writeShellScriptBin "rex" ''
    exec "${rexBundledCommandLine}" "$@"
  '';
  rexOpenWindow = pkgs.writeShellScript "rex-open-window" ''
    "${rexBundledCommandLine}" --autostart=false do client.window.new >/dev/null 2>&1 || exec /usr/bin/open /Applications/Rex.app
  '';
in
{
  custom.vicinae.applicationLaunchCommands."com.superlogical.rex" = "${rexOpenWindow}";

  xdg.configFile."rex" = {
    source = ./program-configuration;
    recursive = true;
  };

  home = {
    packages = [ rexCommandLine ];
    file.".hushlogin".text = "";

    activation.reloadRexConfiguration = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
      if [ -x "${rexBundledCommandLine}" ]; then
        "${rexBundledCommandLine}" config reload >/dev/null 2>&1 || true
      fi
    '';
  };
}
