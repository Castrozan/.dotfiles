{
  claude-code = {
    imports = [
      ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
      ../../agent-harness/harnesses/claude-code
    ];
  };
  clawde = {
    imports = [
      ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
      ../../agent-harness/harnesses/clawde
    ];
  };
  codex = {
    imports = [
      ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
      ../../agent-harness/harnesses/codex
    ];
  };
  grok-build = {
    imports = [
      ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
      ../../agent-harness/harnesses/grok-build
    ];
  };
  opencode = {
    imports = [
      ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
      ../../agent-harness/harnesses/opencode
    ];
  };
  grok-bots = {
    imports = [
      ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
      ../../agent-harness/harnesses/grok-bots
    ];
  };
  default = {
    imports = [
      ../../agent-harness/harnesses/claude-code
      ../../agent-harness/harnesses/clawde
      ../../agent-harness/harnesses/codex
      ../../agent-harness/harnesses/grok-build
      ../../agent-harness/harnesses/opencode
      ../../agent-harness/agent-instructions/agent-instructions-home-manager.nix
    ];
  };
}
