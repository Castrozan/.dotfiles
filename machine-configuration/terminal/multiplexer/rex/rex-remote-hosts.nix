{ lib, hostname }:
let
  remoteMachines = import ./remote-machines.nix { inherit lib hostname; };
  herdrexEndpoints = lib.removeAttrs (import ../../workspace-manager/herdrex/herdrex-endpoints.nix) [
    hostname
  ];
in
map (machine: {
  name = machine;
  locator = "ssh://${machine}";
}) remoteMachines
++ lib.mapAttrsToList (machine: socketPath: {
  name = "${machine}-herdr";
  locator = "ssh://${machine}${socketPath}";
}) herdrexEndpoints
