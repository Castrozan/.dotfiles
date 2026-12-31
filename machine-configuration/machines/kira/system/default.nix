{ ... }:
{
  imports = [
    ../../shared-darwin-system-nix-darwin.nix
  ];

  homebrew.casks = [
    "google-chrome"
  ];
}
