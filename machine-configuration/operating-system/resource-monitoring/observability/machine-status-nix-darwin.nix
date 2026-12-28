{ username, ... }:
{
  imports = [ ../../../../tools/machine-status/nix/nix-darwin.nix ];

  services.machine-status.launchHistory = {
    enable = true;
    reader = username;
  };
}
