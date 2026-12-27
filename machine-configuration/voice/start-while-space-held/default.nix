{ pkgs }:
pkgs.runCommandCC "hex-dictation-start-while-space-held" { } ''
  mkdir -p $out/bin
  $CC -O2 -Wall -Wextra -Werror ${./start_while_space_held.c} -framework ApplicationServices -o $out/bin/hex-dictation-start-while-space-held
''
