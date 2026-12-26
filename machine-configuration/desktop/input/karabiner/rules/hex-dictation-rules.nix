let
  hexDictationCommand = "/Applications/Hex.app/Contents/MacOS/hex dictation";
in
[
  {
    description = "Holding Cmd+Option+Space dictates through Hex until Space is physically released";
    manipulators = [
      {
        type = "basic";
        from = {
          key_code = "spacebar";
          modifiers.mandatory = [
            "command"
            "option"
          ];
        };
        to = [
          {
            shell_command = "${hexDictationCommand} start";
            repeat = false;
          }
        ];
        to_after_key_up = [ { shell_command = "${hexDictationCommand} stop"; } ];
      }
    ];
  }
]
