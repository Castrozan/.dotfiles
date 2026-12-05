{ lib, hostname, ... }:
let
  remoteMachines = import ./remote-machines.nix { inherit lib hostname; };
  rexHostDeclaration = machine: ''rex.host({ label = "${machine}", endpoint = "ssh://${machine}" })'';
in
{
  xdg.configFile."rex/hosts.lua".text =
    lib.concatMapStringsSep "\n" rexHostDeclaration remoteMachines + "\n";
}
