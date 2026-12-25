{ lib, unstable, ... }:
let
  rexdiff = import ./rexdiff-package.nix { inherit unstable; };
  rexFingers = import ./rex-fingers-package.nix { inherit unstable; };
in
{
  home.packages = [
    rexdiff
    rexFingers
  ];

  xdg.configFile = {
    "rex/plugins.lua".source = ./plugins.lua;
    "rex/rexdiff_toggle.lua".text = ''
      local BIN = "${lib.getExe rexdiff}"
      ${builtins.readFile "${rexdiff.src}/cmd/rexdiff/rexdiff_toggle.lua"}
    '';
    "rex/rex_fingers.lua".source = "${rexFingers}/share/rex-fingers/init.lua";
    "rex/rex_fingers_binary.lua".text = ''
      return "${lib.getExe rexFingers}"
    '';
  };
}
