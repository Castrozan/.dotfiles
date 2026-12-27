{
  config,
  lib,
  osConfig,
  pkgs,
  ...
}:
{
  home.activation = {
    checkLinkTargets = lib.mkForce (lib.hm.dag.entryBefore [ "writeBoundary" ] "");

    linkGeneration = lib.mkForce (
      lib.hm.dag.entryAfter [ "writeBoundary" ] ''
        run ${pkgs.python312}/bin/python3 -I ${./scripts/link_home_files.py} \
          ${
            lib.escapeShellArgs [
              osConfig.home-manager.backupFileExtension
              config.home.homeDirectory
            ]
          } \
          "$newGenPath/home-files" ''${oldGenPath:+"$oldGenPath/home-files"}
      ''
    );
  };
}
