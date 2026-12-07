{
  config,
  pkgs,
  lib,
  ...
}:
let
  agentResumePackage =
    import ../../workspace-manager/herdr/agent-resume/herdr-agent-resume-package.nix
      {
        inherit pkgs lib;
      };
  herdrPaneCommandLineOverRex = pkgs.writeShellApplication {
    name = "herdr-pane-command-line-over-rex";
    runtimeInputs = [ pkgs.coreutils ];
    runtimeEnv.REX_COMMAND_LINE = "/etc/profiles/per-user/${config.home.username}/bin/rex";
    text = builtins.readFile ./scripts/herdr_pane_command_line_over_rex.sh;
  };
in
{
  xdg.configFile = {
    "rex/claude_resume.lua".source = ./program-configuration/claude_resume.lua;
    "rex/custom_actions.lua".source = ./program-configuration/custom_actions.lua;
    "rex/agent_resume_action.lua".source =
      pkgs.replaceVars ./program-configuration/agent_resume_action.lua
        {
          agentResumeCommandFinder = lib.getExe agentResumePackage;
          herdrPaneCommandLineOverRex = lib.getExe herdrPaneCommandLineOverRex;
        };
    "rex/key_bindings.lua".source = ./program-configuration/key_bindings.lua;
  };
}
