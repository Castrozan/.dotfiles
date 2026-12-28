{ username, ... }:
{
  imports = [ ../../../../tools/machine-status/nix/nixos.nix ];

  services.machine-status.launchHistory = {
    enable = true;
    reader = username;
  };
}
