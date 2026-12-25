{ config, inputs, ... }:
{
  imports = [ inputs.read-it-later.homeManagerModules.agent ];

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

  programs.ril.agent.skillDirectories = [
    config.clawdeAgentSkillSetDirectories.ril
    "${config.home.homeDirectory}/.dotfiles"
    "${config.home.homeDirectory}/vault"
  ];
}
