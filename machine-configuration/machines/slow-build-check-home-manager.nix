{ pkgs, ... }:
{
  home.packages = [
    (pkgs.runCommand "slow-build-check" { } ''
      sleep 240
      mkdir -p $out/share/slow-build-check
    '')
  ];
}
