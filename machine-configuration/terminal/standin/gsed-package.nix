{
  gnused,
  makeBinaryWrapper,
  runCommandLocal,
}:
runCommandLocal "gsed" { nativeBuildInputs = [ makeBinaryWrapper ]; } ''
  makeWrapper ${gnused}/bin/sed $out/bin/gsed --argv0 sed --add-flags --follow-symlinks
''
