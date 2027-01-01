{ lib, ... }:
let
  privateConfigRoot = ../../../private-configuration;
  kiraPrivateConfigExists = builtins.pathExists (privateConfigRoot + "/machines/kira/clawde-agents");
in
{
  imports = [
    ../shared-darwin-home-manager.nix
    ../../../machine-configuration/desktop/remote-desktop/blooddesk-mac-home-manager.nix


    ../../../machine-configuration/development/version-control/gitlab-contribution-heatmap-refresh-home-manager.nix




    ../../../machine-configuration/development/cloud-services/aws-home-manager.nix
    ../../../machine-configuration/operating-system/storage-maintenance/agent-logs/agent-log-compression-home-manager.nix
    ../../../machine-configuration/development/local-language-models/claude-gemma-home-manager.nix
    ../../../machine-configuration/development/kubernetes/kubeconfig-private-home-manager.nix
  ]
  ++ lib.optionals kiraPrivateConfigExists [
    "${privateConfigRoot}/machines/kira/clawde-agents"
    "${privateConfigRoot}/machines/kira/scheduled-tasks"
    "${privateConfigRoot}/machines/kira/plugin-preferences"
    "${privateConfigRoot}/machines/kira/skills/bai-cli/install/bai-cli-home-manager.nix"
    "${privateConfigRoot}/machines/kira/halo/halo-home-manager.nix"
  ]
  ++ lib.optional (builtins.pathExists ../../../private-configuration/machines/kira/cloudflare-tunnel-connector.nix) ../../../private-configuration/machines/kira/cloudflare-tunnel-connector.nix;

  custom = {
    workMode.enable = true;

  };
}
