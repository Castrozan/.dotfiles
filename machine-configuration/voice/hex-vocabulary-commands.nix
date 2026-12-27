{
  lib,
  runWhenChanged,
  hexCommand,
}:
let
  vocabulary = builtins.fromJSON (builtins.readFile ./hex-vocabulary.json);
  addTerm =
    term: soundsLike:
    "run ${hexCommand} vocabulary add ${lib.escapeShellArg term}"
    + lib.optionalString (
      soundsLike != [ ]
    ) " --sounds-like ${lib.escapeShellArg (lib.concatStringsSep "," soundsLike)}"
    + " >/dev/null";
in
runWhenChanged {
  name = "hex-vocabulary";
  text = lib.concatStringsSep "\n" (lib.mapAttrsToList addTerm vocabulary);
}
