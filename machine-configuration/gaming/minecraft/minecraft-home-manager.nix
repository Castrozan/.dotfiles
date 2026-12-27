{
  latest,
  pkgs,
  lib,
  config,
  isNixOS,
  hostname,
  ...
}:
let
  configurePrismInstances = pkgs.liveCheckoutPath ./scripts/configure_prism_instances.sh;
  prismDirectory = "${config.xdg.dataHome}/PrismLauncher";
in
{
  home.packages = [ latest.prismlauncher ];

  home.activation.prismInstanceSettings = lib.mkIf (isNixOS && hostname == "chise") (
    lib.hm.dag.entryAfter [ "writeBoundary" ] (
      pkgs.runWhenChanged {
        name = "prism-instance-settings";
        observedState = "cat ${configurePrismInstances} ${prismDirectory}/prismlauncher.cfg ${prismDirectory}/instances/*/instance.cfg";
        text = ''
          run ${pkgs.bash}/bin/bash ${configurePrismInstances} \
            ${prismDirectory} ${lib.getExe pkgs.crudini} 3072
        '';
      }
    )
  );
}
