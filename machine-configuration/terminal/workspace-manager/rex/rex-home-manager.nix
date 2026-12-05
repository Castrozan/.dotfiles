{ pkgs, lib, ... }:
let
  rexBundledCommandLine = "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex";
  rexCommandLine = pkgs.writeShellScriptBin "rex" ''
    exec "${rexBundledCommandLine}" "$@"
  '';
  rexOpenWindow = pkgs.writeShellScript "rex-open-window" ''
    rex="${rexBundledCommandLine}"
    application_client=$("$rex" --autostart=false client ls --json 2>/dev/null | ${pkgs.jq}/bin/jq -r 'first(.clients[] | select(.info.kind == "app") | .client_id) // empty')
    if [ -n "$application_client" ] && "$rex" -C "$application_client" do client.window.new >/dev/null 2>&1; then
      exit 0
    fi
    exec /usr/bin/open /Applications/Rex.app
  '';
in
{
  imports = [ ../../multiplexer/rex/rex-hosts-home-manager.nix ];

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
