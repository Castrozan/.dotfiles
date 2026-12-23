{
  userBinPath,
  workModeIsEnabled ? false,
}:
let
  hammerspoonCommandLineBinaryPath = "/opt/homebrew/bin/hs";

  requireWorkMode = if workModeIsEnabled then "${userBinPath}/work-mode require && " else "";

  makeHammerspoonGlobalFunctionCommand =
    hammerspoonGlobalFunctionName:
    "${hammerspoonCommandLineBinaryPath} -c \"${hammerspoonGlobalFunctionName}()\"";

  makeSummonManipulator = letter: shellCommand: {
    type = "basic";
    from = {
      key_code = letter;
      modifiers.mandatory = [ "command" ];
    };
    to = [ { shell_command = shellCommand; } ];
  };
in
[
  {
    description = "Cmd+B summons the personal Google Chrome profile to the current workspace via Hammerspoon";
    manipulators = [
      (makeSummonManipulator "b" (
        makeHammerspoonGlobalFunctionCommand "summonPersonalChromeToCurrentWorkspace"
      ))
    ];
  }
  {
    description = "Cmd+C summons the work Google Chrome profile to the current workspace via Hammerspoon";
    manipulators = [
      (makeSummonManipulator "c" "${requireWorkMode}${makeHammerspoonGlobalFunctionCommand "summonWorkChromeToCurrentWorkspace"}")
    ];
  }
  {
    description = "Cmd+G summons Grok Bot to the current workspace via Hammerspoon";
    manipulators = [
      (makeSummonManipulator "g" (
        makeHammerspoonGlobalFunctionCommand "summonGrokBotToCurrentWorkspace"
      ))
    ];
  }
]
