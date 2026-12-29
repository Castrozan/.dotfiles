{
  pkgs,
  lib,
  hostname,
  ...
}:
let
  remoteHosts = import ../../multiplexer/rex/rex-remote-hosts.nix { inherit lib hostname; };
  remoteHostPairs = map (remoteHost: "${remoteHost.name}=${remoteHost.locator}") remoteHosts;
  rexBundledCommandLine = "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex";
  rexCommandLine = pkgs.writeShellScriptBin "rex" ''
    exec "${rexBundledCommandLine}" "$@"
  '';
  rexOpenWindowOnFocusedSession = pkgs.writeShellScript "rex-open-window-on-focused-session" ''
    exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/open_rex_window_on_focused_session.py} "${rexBundledCommandLine}" "$@"
  '';
in
{
  imports = [
    ../../multiplexer/rex/rex-hosts-home-manager.nix
    ../../multiplexer/rex/rex-key-bindings-home-manager.nix
    ./plugins/rex-plugins-home-manager.nix
  ];

  custom.switchblade.applicationCommands."com.superlogical.rex" = {
    title = "Rex";
    bundlePath = "/Applications/Rex.app";
    command = [ (toString rexOpenWindowOnFocusedSession) ];
  };

  xdg.configFile."rex" = {
    source = ./program-configuration;
    recursive = true;
  };

  launchd.agents.rex-server-in-login-session = {
    enable = true;
    config = {
      Label = "com.dotfiles.rex-server-in-login-session";
      ProgramArguments = [
        rexBundledCommandLine
        "server"
        "start"
      ];
      RunAtLoad = true;
      LimitLoadToSessionType = "Aqua";
    };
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
      run ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/seed_rex_application_remote_hosts.py} ${lib.escapeShellArgs remoteHostPairs} \
        || echo "warning: could not seed the Rex app's remote hosts" >&2
    '';
  };
}
