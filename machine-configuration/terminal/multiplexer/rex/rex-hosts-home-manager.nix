{ lib, hostname, ... }:
let
  remoteHosts = import ./rex-remote-hosts.nix { inherit lib hostname; };
  rexHostDeclaration =
    remoteHost: ''rex.host({ label = "${remoteHost.name}", endpoint = "${remoteHost.locator}" })'';
in
{
  xdg.configFile."rex/hosts.lua".text =
    lib.concatMapStringsSep "\n" rexHostDeclaration remoteHosts + "\n";
}
