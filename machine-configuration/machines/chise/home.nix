{ lib, ... }:
let
  privateConfigRoot = ../../../private-configuration;
  chisePrivateConfigExists = builtins.pathExists (
    privateConfigRoot + "/machines/chise/clawde-agents"
  );
  chiseAvatarDiscordVoice = privateConfigRoot + "/machines/chise/avatar-discord-voice.nix";
in
{
  imports = [
    ./home/git.nix
    ./home/hyprland.nix
    ./home/desktop-shell.nix
    ./home/session-vars.nix
    ./home/chrome-default-browser.nix
    ./home/home-assistant.nix
    ../../../agent-harness/harnesses/clawde/agents/steward.nix
    ./home/ril-agent.nix
    ./home/ril-watcher.nix
    ./home/max-map.nix

    ../shared-home-manager-core.nix
    ../user-packages-lucas-zanoni-home-manager.nix

    ../../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
    ../../security/security-home-manager.nix
    ../../audio/audio-home-manager.nix
    ../../../agent-harness/harnesses/claude-code
    ../../../agent-harness/harnesses/clawde
    ../../../agent-harness/harnesses/codex
    ../../desktop/appearance/toolkits/toolkits-home-manager.nix
    ../../desktop/desktop-environments/hyprland/hyprland-home-manager.nix
    ../../../agent-harness/harnesses/opencode
    ../../../agent-harness/harnesses/pi
    ../../../agent-harness/harnesses/grok-build
    ../../../repository/verification/tooling/testing-home-manager.nix
    ../../development/local-language-models/llama-cpp-home-manager.nix

    ../../terminal/shell/bash/bash-home-manager.nix
    ../../terminal/multiplexer/rex/rex-home-manager.nix
    ../../terminal/workspace-manager/herdr/herdr-home-manager.nix
    (import ../../terminal/workspace-manager/herdrex/herdrex-home-manager.nix {
      socketPath = import ./herdrex-socket-path.nix;
    })
    ../../terminal/emulators/wezterm/wezterm-home-manager.nix
    ../../terminal/file-manager/yazi/yazi-home-manager.nix
    ../../terminal/terminal-command-packages-home-manager.nix
    ../../terminal/blood-search-tools/blood-search-tools-home-manager.nix

    ../../editors/neovim-home-manager.nix

    ../../browsers/chrome/chrome-global-linux-home-manager.nix

    ../../desktop/clipboard-history/clipse-home-manager.nix
    ../../desktop/appearance/fonts/fonts-home-manager.nix
    ../../desktop/applications/grok-bot/grok-bot-home-manager.nix

    ../../development/cost-monitoring/ccusage-home-manager.nix
    ../../development/development-environments/devenv-home-manager.nix
    ../../development/version-control/lazygit-home-manager.nix
    ../../development/version-control/glab-home-manager.nix
    ../../development/model-context-protocol/mcporter-home-manager.nix

    ../../media/media-command-packages-home-manager.nix
    ../../media/media-generation/media-generation-home-manager.nix
    ../../media/avatar/avatar-home-manager.nix

    ../../operating-system/package-management/system-command-packages-home-manager.nix
    ../../operating-system/resource-monitoring/btop-home-manager.nix
    ../../operating-system/resource-monitoring/observability/observability-home-manager.nix
    ../../operating-system/storage-maintenance/nix-store/stale-symlink-cleanup-home-manager.nix
    ../../operating-system/storage-maintenance/trash/trash-retention-home-manager.nix

    ../../devices/mice/corsair-mouse/corsair-mouse-home-manager.nix

    ../../network/ssh/ssh-private-home-manager.nix

    ../../voice/hex-home-manager.nix

    ../../gaming/horizon/horizon-home-manager.nix
    ../../gaming/minecraft/minecraft-home-manager.nix
    ../../gaming/vesktop/vesktop-home-manager.nix

    ../../desktop/input/vial/vial-home-manager.nix
    ../../media/obsidian/obsidian-home-manager.nix
    ../../media/content-summarization/summarize-home-manager.nix
  ]
  ++ lib.optionals chisePrivateConfigExists [
    "${privateConfigRoot}/machines/chise/clawde-agents"
  ]
  ++ lib.optional (builtins.pathExists chiseAvatarDiscordVoice) chiseAvatarDiscordVoice;
}
