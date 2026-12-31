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
  repositoryVariables = pkgs.runCommand "git-repository-variables" { } ''
    ${pkgs.git}/bin/git rev-parse --local-env-vars > "$out"
  '';
  replayCommand = pkgs.writeShellApplication {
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
      mapfile -t repository_variables < ${repositoryVariables}
      unset "''${repository_variables[@]}"
      exec nice -n 19 ${replay}/bin/replay "$@"
    '';
  };
  replayHook = pkgs.runCommand "replay-hook" { nativeBuildInputs = [ pkgs.makeBinaryWrapper ]; } ''
    makeBinaryWrapper ${replay}/bin/replay $out/bin/replay-hook --add-flags hook \
      --prefix PATH : ${pkgs.git}/bin
  '';
in
pkgs.symlinkJoin {
  name = "replay";
  paths = [
    replayCommand
    replayHook
  ];
}
