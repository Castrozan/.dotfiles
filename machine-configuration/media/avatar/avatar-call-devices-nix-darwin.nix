{ pkgs, inputs, ... }:
{
  imports = [ inputs.avatar.darwinModules.default ];

  services.avatar.callDevices = {
    enable = true;
    package = import ./avatar-prebuilt-package.nix { inherit pkgs inputs; };
  };
}
