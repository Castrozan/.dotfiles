{ pkgs, ... }:
{
  home.packages = [
    (pkgs.runCommand "slow-build-check" { } ''
      sleep ${if pkgs.stdenv.isDarwin then "240" else "241"}
      mkdir -p $out/share/slow-build-check
    '')
  ];
}
