{ pkgs }:
pkgs.runCommandCC "start-while-space-held" { } ''
  mkdir -p $out/bin
  $CC -O2 -Wall -Wextra -Werror ${./start_while_space_held.c} -framework ApplicationServices -o $out/bin/start-while-space-held
''
