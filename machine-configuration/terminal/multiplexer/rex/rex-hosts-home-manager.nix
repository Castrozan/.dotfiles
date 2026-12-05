{ lib, hostname, ... }:
let
  machinesReachableOverSecureShell = [
    "kira"
    "rin"
    "chise"
  ];
  remoteMachines = lib.remove hostname machinesReachableOverSecureShell;
  rexHostDeclaration = machine: ''rex.host({ label = "${machine}", endpoint = "ssh://${machine}" })'';
in
{
  xdg.configFile."rex/hosts.lua".text =
    lib.concatMapStringsSep "\n" rexHostDeclaration remoteMachines + "\n";
}
