{ gnused, writeShellScriptBin }:
writeShellScriptBin "gsed" ''
  exec ${gnused}/bin/sed --follow-symlinks "$@"
''
