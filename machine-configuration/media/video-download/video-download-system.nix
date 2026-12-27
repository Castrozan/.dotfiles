{
  pkgs,
  lib,
  latest,
  ...
}:
{
  environment.systemPackages = [
    (lib.hiPrio (import ./video-download-package.nix { inherit pkgs latest; }))
  ];
}
