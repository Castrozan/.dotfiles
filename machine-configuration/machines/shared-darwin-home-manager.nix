{ inputs, ... }:
{
  imports = [
    ./user-packages-lucas-zanoni-home-manager.nix

    ../development/version-control/git-private-home-manager.nix
    ../network/ssh/ssh-private-home-manager.nix
    ./session-variables-lucas-zanoni-home-manager.nix
    ../../agent-harness/harnesses/clawde/agents/steward.nix
    ../media/avatar/avatar-home-manager.nix

    ./shared-home-manager-core.nix

    ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix

    ../../agent-harness/harnesses/claude-code
    ../../agent-harness/harnesses/clawde
    ../../agent-harness/harnesses/codex
    ../../agent-harness/harnesses/opencode
    ../../agent-harness/harnesses/pi
    ../../agent-harness/harnesses/grok-build
    ../../repository/verification/tooling/testing-home-manager.nix

    ../terminal/shell/bash/bash-home-manager.nix
    ../terminal/standin/standin-home-manager.nix
    ../terminal/terminal-command-packages-home-manager.nix
    ../terminal/workspace-manager/rex/rex-home-manager.nix
    ../terminal/file-manager/yazi/yazi-home-manager.nix

    ../editors/neovim-home-manager.nix
    ../editors/jetbrains-idea/jetbrains-idea-home-manager.nix

    ../desktop/appearance/theming/theming-home-manager.nix
    ../desktop/window-management/hammerspoon-home-manager.nix
    ../desktop/applications/launcher/switchblade-home-manager.nix
    ../browsers/brave/brave-profile-preferences-home-manager.nix
    ../browsers/chrome/chrome-profile-launchers-home-manager.nix
    ../browsers/firefox/firefox-home-manager.nix
    ../gaming/minecraft/minecraft-home-manager.nix
    ../desktop/appearance/fonts/fonts-home-manager.nix
    ../desktop/input/karabiner/karabiner-home-manager.nix
    ../desktop/input/keyboard-layout/keyboard-layout-home-manager.nix
    ../voice/blood-hex-home-manager.nix
    inputs.home-assistant.homeManagerModules.remote

    ../development/continuous-integration/mac-ci-fallback-home-manager.nix
    ../development/cost-monitoring/ccusage-home-manager.nix
    ../development/development-environments/devenv-home-manager.nix
    ../development/version-control/git-home-manager.nix
    ../development/version-control/glab-home-manager.nix
    ../development/issue-tracking/jira-home-manager.nix
    ../development/local-language-models/local-decisions-home-manager.nix
    ../development/version-control/lazygit-home-manager.nix
    ../development/version-control/sap-home-manager.nix

    ../operating-system/memory-guard/memory-guard-home-manager.nix
    ../operating-system/resource-monitoring/btop-home-manager.nix
    ../operating-system/storage-maintenance/agent-logs/agent-log-compression-home-manager.nix
    ../operating-system/storage-maintenance/temporary-directory/temporary-directory-cleanup-home-manager.nix

    ../devices/mice/corsair-mouse/corsair-mouse-home-manager.nix

    ../security/secrets/agenix-home-manager.nix
    ../security/password-manager/bitwarden-home-manager.nix

    ../network/tailscale/tailscale-daemon-home-manager.nix

    ../network/cloudflare-tunnel-connector/cloudflare-tunnel-connector-home-manager.nix

    ../media/obsidian/obsidian-home-manager.nix
    ../media/media-generation/media-generation-home-manager.nix

    "${inputs.private-config}/sb-toolkit"
  ];

  homeAssistant.remoteSshHost = "chise";
}
