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
        to = [ { key_code = "f19"; } ];
      }
    ];
  }
]
