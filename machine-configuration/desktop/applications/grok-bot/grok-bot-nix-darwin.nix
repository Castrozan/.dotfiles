{
  homebrew.casks = [ "grok-bot" ];

  launchd.user.agents.grok-bot.serviceConfig = {
    Label = "com.dotfiles.grok-bot";
    ProgramArguments = [ "/Applications/Grok Bot.app/Contents/MacOS/Grok Bot" ];
    LimitLoadToSessionType = "Aqua";
    KeepAlive = true;
    RunAtLoad = true;
  };
}
