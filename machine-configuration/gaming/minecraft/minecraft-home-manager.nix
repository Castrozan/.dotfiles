{
  latest,
  pkgs,
  lib,
  config,
  isNixOS,
  hostname,
  ...
}:
{
  home.packages = [ latest.prismlauncher ];

  home.activation.prismInstanceSettings = lib.mkIf (isNixOS && hostname == "chise") (
    lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      run ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/configure_prism_instances.sh} \
        ${lib.escapeShellArg "${config.xdg.dataHome}/PrismLauncher"} ${lib.getExe pkgs.crudini} 3072
    ''
  );
}
