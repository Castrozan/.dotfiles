{ userBinPath }:
let
  activatedTerminalWindowCommand = "/usr/bin/open -n -a WezTerm --args start --always-new-process --";
in
[
  {
    description = "Cmd+Shift+M opens the model sheet in a terminal window";
    manipulators = [
      {
        type = "basic";
        from = {
          key_code = "m";
          modifiers.mandatory = [
            "command"
            "shift"
          ];
        };
        to = [
          {
            shell_command = "${activatedTerminalWindowCommand} ${userBinPath}/model-sheet --chart";
          }
        ];
      }
    ];
  }
]
