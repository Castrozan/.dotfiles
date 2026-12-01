{ config, ... }:
let
  applicationDirectory = "${config.users.users.${config.system.primaryUser}.home}/Applications";
in
{
  homebrew.casks = [
    {
      name = "grok-bot";
      args.appdir = applicationDirectory;
    }
  ];

  launchd.user.agents.grok-bot.serviceConfig = {
    Label = "com.dotfiles.grok-bot";
    ProgramArguments = [ "${applicationDirectory}/Grok Bot.app/Contents/MacOS/Grok Bot" ];
    LimitLoadToSessionType = "Aqua";
    KeepAlive.SuccessfulExit = false;
    RunAtLoad = true;
  };
}
