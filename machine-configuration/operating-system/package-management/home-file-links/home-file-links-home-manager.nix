{
  config,
  lib,
  osConfig,
  pkgs,
  ...
}:
let
  python = "${pkgs.python312}/bin/python3 -I";

  sourceInStore =
    file:
    let
      sourcePath = toString file.source;
    in
    if builtins.hasContext sourcePath then
      file.source
    else
      builtins.path {
        path = file.source;
        name = config.lib.strings.storeFileName (baseNameOf sourcePath);
      };

  parentDirectoriesFirst = lib.sortOn (file: lib.stringLength file.target);

  homeFileEntries = map (file: {
    inherit (file)
      target
      executable
      recursive
      ignorelinks
      ;
    source = "${sourceInStore file}";
  }) (parentDirectoriesFirst (lib.filter (file: file.enable) (lib.attrValues config.home.file)));
in
{
  home-files = lib.mkForce (
    pkgs.runCommandLocal "home-manager-files"
      {
        nativeBuildInputs = [ pkgs.lndir ];
        homeFileEntries = builtins.toJSON homeFileEntries;
        passAsFile = [ "homeFileEntries" ];
      }
      ''
        ${python} ${./scripts/assemble_home_files.py} "$homeFileEntriesPath" "$out"
      ''
  );

  home.activation = {
    checkLinkTargets = lib.mkForce (lib.hm.dag.entryBefore [ "writeBoundary" ] "");

    linkGeneration = lib.mkForce (
      lib.hm.dag.entryAfter [ "writeBoundary" ] ''
        run ${python} ${./scripts/link_home_files.py} \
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
