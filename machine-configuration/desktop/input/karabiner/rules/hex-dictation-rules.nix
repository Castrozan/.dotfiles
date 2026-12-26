let
  hexDictationCommand = "/Applications/Hex.app/Contents/MacOS/hex dictation";
  heldLongEnoughToStopOnRelease = "hex_dictation_held";
  setHeldLongEnough = value: {
    set_variable = {
      name = heldLongEnoughToStopOnRelease;
      inherit value;
    };
  };
in
[
  {
    description = "Cmd+Option+Space dictates through Hex until Space is physically released, or hands-free after a tap";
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
        parameters."basic.to_if_held_down_threshold_milliseconds" = 300;
        to = [
          (setHeldLongEnough 0)
          {
            shell_command = "${hexDictationCommand} toggle";
            repeat = false;
          }
        ];
        to_if_held_down = [ (setHeldLongEnough 1) ];
        to_after_key_up = [
          {
            shell_command = "${hexDictationCommand} stop";
            conditions = [
              {
                type = "variable_if";
                name = heldLongEnoughToStopOnRelease;
                value = 1;
              }
            ];
          }
        ];
      }
    ];
  }
]
