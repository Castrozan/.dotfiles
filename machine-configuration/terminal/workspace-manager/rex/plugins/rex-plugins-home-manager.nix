{
  lib,
  pkgs,
  unstable,
  ...
}:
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
    "rex/rexdiff_toggle.lua".source = "${rexdiff}/share/rexdiff/rexdiff_toggle.lua";
    "rex/rex_fingers.lua".source = "${rexFingers}/share/rex-fingers/init.lua";
    "rex/plugins.lua".source = pkgs.replaceVars ./plugins.lua {
      rexFingersCommand = lib.getExe rexFingers;
    };
  };
}
