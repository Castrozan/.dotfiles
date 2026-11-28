{
  pkgs,
  inputs,
  homeDir,
  nodejs,
  chromePackage,
}:
let
  chromeDevtoolsCli = import "${inputs.chrome-devtools-toolkit}/chrome-devtools-cli.nix" {
    inherit
      pkgs
      homeDir
      nodejs
      chromePackage
      ;
  };
  opencli = import ./opencli-jobs.nix { inherit pkgs nodejs inputs; };
in
{
  inherit chromeDevtoolsCli;
  packages = [ chromeDevtoolsCli ] ++ opencli.packages;
}
