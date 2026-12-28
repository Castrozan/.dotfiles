{ pkgs, inputs }: inputs.avatar.packages.${pkgs.stdenv.hostPlatform.system}.avatar
