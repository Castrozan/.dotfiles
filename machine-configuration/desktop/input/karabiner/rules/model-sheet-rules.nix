{ userBinPath }:
let
  weztermBinaryPath = "/opt/homebrew/bin/wezterm";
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
            shell_command = "${weztermBinaryPath} start -- sh -c '${userBinPath}/model-sheet --chart | less -R'";
          }
        ];
      }
    ];
  }
]
