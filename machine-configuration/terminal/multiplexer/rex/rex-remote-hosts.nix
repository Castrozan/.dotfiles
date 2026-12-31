{ lib, hostname }:
map (machine: {
  name = machine;
  locator = "ssh://${machine}";
}) (import ./remote-machines.nix { inherit lib hostname; })
