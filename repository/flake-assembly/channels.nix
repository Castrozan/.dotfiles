{ inputs, system }:
let
  importChannel =
    source:
    import source {
      inherit system;
      config.allowUnfree = true;
    };

  unstable = importChannel inputs.nixpkgs-unstable;

  latestSharesUnstableSource = inputs.nixpkgs-latest.narHash == inputs.nixpkgs-unstable.narHash;
in
{
  pkgs = importChannel inputs.nixpkgs;

  inherit unstable;

  latest = if latestSharesUnstableSource then unstable else importChannel inputs.nixpkgs-latest;
}
