{ inputs, ... }:
{
  imports = [
    inputs.rex.homeManagerModules.default
    ./rex-hosts-home-manager.nix
  ];

  services.rex.enable = true;

  xdg.configFile."rex/init.lua".text = ''
    require("hosts")
  '';
}
