final: _previous: {
  runWhenChanged =
    {
      name,
      stateDirectory ? "$HOME/.local/state/dotfiles/activation",
      text,
      observedState ? "",
    }:
    let
      record = "${stateDirectory}/${name}";
      declaredFingerprint = builtins.hashString "sha256" (builtins.unsafeDiscardStringContext text);
      functionName = "fingerprint_${final.lib.replaceStrings [ "-" ] [ "_" ] name}";
    in
    ''
      ${functionName}() {
        printf '%s ' ${declaredFingerprint}
        ( set +e; ${
          if observedState == "" then ":" else observedState
        }; : ) 2>/dev/null | ${final.coreutils}/bin/sha256sum
      }
      if [ "$(${final.coreutils}/bin/cat "${record}" 2>/dev/null || true)" != "$(${functionName})" ]; then
      ${text}
        if [ -z "''${DRY_RUN:-}" ]; then
          ${final.coreutils}/bin/mkdir -p "${stateDirectory}"
          ${functionName} > "${record}"
        fi
      fi
    '';
}
