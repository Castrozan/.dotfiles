{
  pkgs,
  username,
  home-version,
  ...
}:
{
  imports = [
    ../development/cloud-services/agent-api/agent-api-home-manager.nix
    ../development/cloud-services/cloudflare-cli/cloudflare-cli-home-manager.nix
    ../development/cloud-services/google-workspace-cli/google-workspace-cli-home-manager.nix
    ../operating-system/health-check/health-check-home-manager.nix
    ../operating-system/storage-maintenance/rust-build-output/rust-build-output-retention-home-manager.nix
    ../media/video-production/shorts-automation-home-manager.nix
  ];

  home = {
    inherit username;
    homeDirectory =
      if pkgs.stdenv.hostPlatform.isDarwin then "/Users/${username}" else "/home/${username}";
    stateVersion = home-version;
  };
  programs.home-manager.enable = true;
  news.display = "silent";
}
