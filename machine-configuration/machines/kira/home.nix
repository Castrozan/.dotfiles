{ config, lib, ... }:
let
  privateConfigRoot = ../../../private-configuration;
  kiraPrivateConfigExists = builtins.pathExists (privateConfigRoot + "/machines/kira/clawde-agents");
in
{
  imports = [
    ../shared-darwin-home-manager.nix

    ../../../machine-configuration/voice/blood-hex-home-manager.nix

    ../../../machine-configuration/development/version-control/gitlab-contribution-heatmap-refresh-home-manager.nix

    ../../../machine-configuration/browsers/firefox/firefox-home-manager.nix

    ../../../machine-configuration/editors/jetbrains-idea/jetbrains-idea-home-manager.nix

    ../../../machine-configuration/gaming/minecraft/minecraft-home-manager.nix

    ../../../machine-configuration/development/cloud-services/aws-home-manager.nix
    ../../../machine-configuration/development/cloud-services/bitwarden-cli-home-manager.nix
    ../../../machine-configuration/development/model-context-protocol/mcporter-home-manager.nix
    ../../../machine-configuration/development/local-language-models/claude-gemma-home-manager.nix
    ../../../machine-configuration/development/local-language-models/local-decisions-home-manager.nix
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

  home.sessionVariables.CHROME_BIN = "${config.home.profileDirectory}/bin/chromium";

  custom = {
    workMode.enable = true;

    cockpitSessionBridge = {
      enable = true;
      tmuxEnumerationSocket = "";
      tmuxMutationSocket = "";
    };
  };
}
