{ pkgs, inputs, ... }:
{
  home.packages = with inputs.agent-api.packages.${pkgs.stdenv.hostPlatform.system}; [
    media-film
    media-image
    media-movie
    media-speech
    media-video
  ];
}
