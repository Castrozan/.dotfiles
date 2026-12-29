{ userBinPath }:
let
  rex = "${userBinPath}/rex";
  modelSheetInRex = "session=$(${rex} new 'Model sheet' -- ${userBinPath}/model-sheet --chart) && ${rex} -C \"$(/usr/sbin/scutil --get LocalHostName)\" do session.select session_id=\"$session\" && /usr/bin/open -a Rex";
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
            shell_command = modelSheetInRex;
          }
        ];
      }
    ];
  }
]
