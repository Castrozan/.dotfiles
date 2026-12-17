{ lib, hostname }:
let
  remoteMachines = import ./remote-machines.nix { inherit lib hostname; };
  chiseHerdrexSocketPath = import ../../../machines/chise/herdrex-socket-path.nix;
in
map (machine: {
  name = machine;
  locator = "ssh://${machine}";
}) remoteMachines
++ lib.optional (hostname != "chise") {
  name = "chise-herdr";
  locator = "ssh://chise${chiseHerdrexSocketPath}";
}
