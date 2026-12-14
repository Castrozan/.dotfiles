{
  pkgs,
  config,
  inputs,
  isDarwin,
  ...
}:
let
  packagesWithCachedActivator = pkgs // {
    deploy-rs.deploy-rs = pkgs.deploy-rs;
  };
  inherit ((inputs.deploy-rs.overlays.default packagesWithCachedActivator pkgs).deploy-rs.lib)
    activate
    ;
  activateSystem = if isDarwin then activate.darwin else activate.nixos;
in
{
  system.build.deployRsActivatableSystem = activateSystem { inherit config; };
}
