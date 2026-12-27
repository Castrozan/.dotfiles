{ config, ... }:
{
  imports = [ ../../../../tools/read-it-later/agent/home-manager.nix ];

  clawdeAgentSkillSets.ril = [
    "ril"
    "forge"
    "browser"
    "desktop"
    "research"
    "obsidian"
    "orchestrate"
    "wellput"
  ];

  programs.ril.agent.notificationCommand = "agent-notify";

  programs.ril.agent.skillDirectories = [
    config.clawdeAgentSkillSetDirectories.ril
    "${config.home.homeDirectory}/.dotfiles"
    "${config.home.homeDirectory}/vault"
  ];
}
