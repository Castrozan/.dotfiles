{ pkgs, ... }:
let
  version = "0.22.5";
  release =
    {
      aarch64-darwin = {
        target = "aarch64-apple-darwin";
        sha256 = "1d2a9ffd5bc9b2c2c4b48630daf082fad13d9e57d741988a2c248eed562f7dac";
      };
      x86_64-linux = {
        target = "x86_64-unknown-linux-musl";
        sha256 = "4db473dde4b1ab872e4ff35d769b0d4af1f1a6441a605e79d5cf8ada9c87e920";
      };
    }
    .${pkgs.stdenv.hostPlatform.system};
  googleWorkspaceCli = pkgs.runCommand "gws-${version}" { } ''
    mkdir -p $out/bin
    tar -xzf ${
      pkgs.fetchurl {
        url = "https://github.com/googleworkspace/cli/releases/download/v${version}/google-workspace-cli-${release.target}.tar.gz";
        inherit (release) sha256;
      }
    }
    install -m 0755 "$(find . -type f -name gws | head -1)" $out/bin/gws
  '';
in
{
  home.packages = [ googleWorkspaceCli ];
}
