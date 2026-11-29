{ pkgs, inputs, ... }:
{
  environment.systemPackages = [ (import ./python-test-environment.nix { inherit pkgs inputs; }) ];
}
