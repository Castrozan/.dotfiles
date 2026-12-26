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
}
