{ git, runCommandLocal }:
let
  gitReadingEscapesAsOnLinux = git.overrideAttrs (previous: {
    postPatch = (previous.postPatch or "") + ''
      substituteInPlace compat/regcomp_enhanced.c \
        --replace-fail 'if (!(cflags & REG_EXTENDED))' ""
    '';
    doInstallCheck = false;
  });
in
runCommandLocal "regex-git" { } ''
  mkdir -p $out/bin
  ln -s ${gitReadingEscapesAsOnLinux}/bin/git $out/bin/regex-git
''
