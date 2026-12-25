{ pkgs, inputs }:
let
  pythonTestEnvironment = import ./python-test-environment.nix { inherit pkgs inputs; };
in
pkgs.buildEnv {
  name = "dotfiles-test-suite-environment";
  paths = [
    pythonTestEnvironment
    inputs.agent-api.packages.${pkgs.stdenv.hostPlatform.system}.media-ffmpeg
    pkgs.ast-grep
    pkgs.neovim
    pkgs.nodejs_22
    pkgs.pyright
    pkgs.ripgrep
    pkgs.time
  ]
  ++ pkgs.lib.optional pkgs.stdenv.hostPlatform.isLinux pkgs.mpv;
}
