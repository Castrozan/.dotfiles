{
  inputs,
  pkgs,
}:
let
  blood = inputs.blood-nix;
  system = pkgs.stdenv.hostPlatform.system;
  replay = blood.lib.${system}.buildBloodPackage {
    pname = "replay";
    version = "0.1.0";
    src = ./replay;
    doCheck = false;
  };
in
pkgs.writeShellApplication {
  name = "replay";
  runtimeInputs = [
    pkgs.coreutils
    pkgs.git
    pkgs.gnutar
    pkgs.python312
    pkgs.sqlite
    blood.packages.${system}.blood
  ]
  ++ pkgs.lib.optional pkgs.stdenv.hostPlatform.isLinux pkgs.bubblewrap;
  text = ''
    mapfile -t repository_variables < <(git rev-parse --local-env-vars)
    unset "''${repository_variables[@]}"
    exec nice -n 19 ${replay}/bin/replay "$@"
  '';
}
