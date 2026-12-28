{
  pkgs,
  lib,
  inputs,
  username,
  isNixOS,
  isDarwin,
  ...
}:
let
  release = inputs.blood-nix.legacyPackages.${pkgs.stdenv.hostPlatform.system}.blood_0_0_25;

  bloodProgram =
    name:
    "${
      release.buildBloodPackage {
        pname = name;
        inherit (release) version;
        src = release.source;
        entry = "${name}.main";
        doCheck = false;
      }
    }/bin/${name}";

  replacements = import ./replacements.nix { inherit pkgs isDarwin bloodProgram; };
  buildLauncher = import ./launcher/build-launcher.nix { inherit pkgs lib; };
  launchers = map lib.hiPrio (lib.mapAttrsToList buildLauncher replacements);
in
{
  environment.systemPackages = lib.mkIf isDarwin launchers;
  home-manager.users.${username}.home.packages = lib.mkIf isNixOS launchers;
}
