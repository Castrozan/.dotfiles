{ pkgs, lib }:
commandName:
{
  original,
  replacement,
  onlyWithOptions ? [ ],
  argumentsForOriginal ? [ ],
  argumentsForOriginalUnderDecimalComma ? [ ],
  overlappingPathsForOriginal ? false,
  rejectionMessages ? [ ],
}:
let
  toCString = builtins.toJSON;
  toCStringItems = lib.concatMapStrings (item: "${toCString item}, ");

  replacementHeader = pkgs.writeTextDir "replacement.h" ''
    #define ORIGINAL_NAME ${toCString commandName}
    #define ORIGINAL_PATH ${toCString original}
    #define REPLACEMENT_NAME ${toCString (baseNameOf replacement)}
    #define REPLACEMENT_PATH ${toCString replacement}
    #define ONLY_WITH_OPTIONS ${toCStringItems onlyWithOptions}
    #define ARGUMENTS_FOR_ORIGINAL ${toCStringItems argumentsForOriginal}
    #define ARGUMENTS_FOR_ORIGINAL_UNDER_DECIMAL_COMMA ${toCStringItems argumentsForOriginalUnderDecimalComma}
    #define OVERLAPPING_PATHS_FOR_ORIGINAL ${if overlappingPathsForOriginal then "1" else "0"}
    #define REJECTION_MESSAGES ${toCStringItems rejectionMessages}
  '';
in
pkgs.runCommandCC "${commandName}-replacement" { } ''
  mkdir -p $out/bin
  $CC -O2 -Wall -Wextra -Werror -I${replacementHeader} ${./.}/launcher.c -o $out/bin/${commandName}
''
