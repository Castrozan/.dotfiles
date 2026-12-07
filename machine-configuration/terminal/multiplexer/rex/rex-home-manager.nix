{
  config,
  inputs,
  lib,
  ...
}:
{
  imports = [
    inputs.rex.homeManagerModules.default
    ./rex-hosts-home-manager.nix
    ./rex-key-bindings-home-manager.nix
  ];

  services.rex.enable = true;

  programs.rex.config = ''
    require("custom_actions")
    require("key_bindings")
    require("hosts")
    require("claude_resume")
    require("pi_resume")
  '';

  home.activation.reloadRexConfiguration = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
    run --silence ${lib.getExe config.services.rex.package} --autostart=false config reload || true
  '';
}
