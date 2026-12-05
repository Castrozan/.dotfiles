{
  pkgs,
  lib,
  hostname,
  ...
}:
let
  remoteMachines = import ../../multiplexer/rex/remote-machines.nix { inherit lib hostname; };
  rexBundledCommandLine = "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex";
  rexCommandLine = pkgs.writeShellScriptBin "rex" ''
    exec "${rexBundledCommandLine}" "$@"
  '';
  rexOpenWindowOnFocusedSession = pkgs.writeShellScript "rex-open-window-on-focused-session" ''
    exec ${pkgs.python312}/bin/python3 ${./scripts/open_rex_window_on_focused_session.py} "${rexBundledCommandLine}" "$@"
  '';
in
{
  imports = [
    ../../multiplexer/rex/rex-hosts-home-manager.nix
    ../../multiplexer/rex/rex-key-bindings-home-manager.nix
  ];

  custom.vicinae.applicationLaunchCommands."com.superlogical.rex" =
    toString rexOpenWindowOnFocusedSession;

  xdg.configFile."rex/focused_session_window_opener.lua".text = ''
    return "${rexOpenWindowOnFocusedSession}"
  '';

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

    activation.seedRexApplicationRemoteHosts = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      run ${pkgs.python312}/bin/python3 ${./scripts/seed_rex_application_remote_hosts.py} ${lib.escapeShellArgs remoteMachines} \
        || echo "warning: could not seed the Rex app's remote hosts" >&2
    '';
  };
}
