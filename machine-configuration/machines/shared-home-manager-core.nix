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
    ../operating-system/resource-monitoring/observability/machine-status-home-manager.nix
    ../operating-system/package-management/home-file-links/home-file-links-home-manager.nix
    ../development/rust-builds/cargo-configuration-home-manager.nix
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
  manual.manpages.enable = false;
}
