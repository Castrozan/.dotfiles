{
  config,
  isDarwin,
  lib,
  pkgs,
  ...
}:
let
  nodeModules = pkgs.importNpmLock.buildNodeModules {
    npmRoot = ./read-it-later-save/runtime;
    nodejs = pkgs.nodejs_22;
  };
  vault = "${config.home.homeDirectory}/vault";
in
{
  home.packages = lib.mkIf isDarwin [
    (pkgs.writeShellScriptBin "read-it-later-save" ''
      export NODE_PATH="${nodeModules}/node_modules"
      exec ${pkgs.nodejs_22}/bin/node ${pkgs.liveCheckoutPath ./read-it-later-save/save_note.js} "${vault}/.obsidian/plugins/obsidian-read-it-later/main.js" "${vault}"
    '')
  ];
}
