{ inputs, ... }:
{
  imports = [
    inputs.rex.homeManagerModules.default
    ./rex-hosts-home-manager.nix
  ];

  services.rex.enable = true;

  programs.rex.config = ''
    require("hosts")
  '';
}
