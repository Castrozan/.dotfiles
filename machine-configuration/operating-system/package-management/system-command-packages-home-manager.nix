{
  inputs,
  pkgs,
  hostname,
  ...
}:
let
  rebuild = import ./system-rebuild/scripts/rebuild { inherit inputs pkgs hostname; };
  mkSystemPythonScript =
    name: file:
    pkgs.writeShellScriptBin name ''
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath file} "$@"
    '';
in
{
  imports = [ ../../desktop/input/mouse/mouse-polling-rate-home-manager.nix ];

  home.packages = [
    rebuild
    (mkSystemPythonScript "nix-gc" ../storage-maintenance/nix-store/scripts/nix_gc.py)
  ];
}
