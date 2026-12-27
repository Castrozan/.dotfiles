{ config, ... }:
{
  imports = [ ../../../../tools/read-it-later/watcher/home-manager.nix ];

  clawdeAgentSkillSets.ril-watcher = [
    "ril"
    "forge"
    "browser"
    "desktop"
    "research"
  ];

  programs.ril.watcher.skillDirectories = [
    config.clawdeAgentSkillSetDirectories.ril-watcher
    "${config.home.homeDirectory}/.dotfiles"
    "${config.home.homeDirectory}/vault"
  ];
}
