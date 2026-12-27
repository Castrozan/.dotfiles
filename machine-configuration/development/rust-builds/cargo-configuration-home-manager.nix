{ lib, pkgs, ... }:
let
  unusedDays = 5;
  largestSizeGigabytesPerBuildOutput = 25;

  privacyProtectedDarwinHomeDirectoryNames = [
    "Desktop"
    "Documents"
    "Downloads"
    "Library"
    "Movies"
    "Music"
    "Pictures"
    "Public"
  ];

  skippedHomeDirectoryArguments = lib.concatMapStringsSep " " (
    name: "--skipped-home-directory-name ${name}"
  ) (lib.optionals pkgs.stdenv.hostPlatform.isDarwin privacyProtectedDarwinHomeDirectoryNames);

  compileAfterDailyBuildOutputRetention = pkgs.writeShellScript "compile-after-daily-build-output-retention" ''
    last_retention="''${XDG_STATE_HOME:-$HOME/.local/state}/rust-build-output-retention/last-run"
    if [ -z "$(${pkgs.findutils}/bin/find "$last_retention" -mmin -1440 2>/dev/null)" ] \
      && ${pkgs.coreutils}/bin/mkdir -p "''${last_retention%/*}" && ${pkgs.coreutils}/bin/touch "$last_retention"; then
      ${pkgs.coreutils}/bin/nice -n 19 ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/remove_expired_cargo_build_output.py} \
        --unused-days ${toString unusedDays} --largest-size-gigabytes ${toString largestSizeGigabytesPerBuildOutput} \
        --home-directory "$HOME" ${skippedHomeDirectoryArguments} </dev/null >"$last_retention.log" 2>&1 &
    fi
    exec "$@"
  '';

  cargoConfiguration = (pkgs.formats.toml { }).generate "cargo-config.toml" (
    {
      profile.dev.debug = "line-tables-only";
      build = {
        incremental = false;
        rustc-wrapper = "${compileAfterDailyBuildOutputRetention}";
      };
    }
    // lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux {
      target.${pkgs.stdenv.hostPlatform.rust.rustcTarget}.rustflags = [
        "-C"
        "link-arg=-fuse-ld=mold"
        "-C"
        "link-arg=-B${pkgs.mold}/bin/"
      ];
    }
  );
in
{
  home.file.".cargo/config.toml".source = cargoConfiguration;
}
