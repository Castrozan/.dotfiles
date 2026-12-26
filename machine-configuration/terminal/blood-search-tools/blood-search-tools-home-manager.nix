{
  pkgs,
  lib,
  inputs,
  ...
}:
let
  release = inputs.blood-nix.legacyPackages.${pkgs.stdenv.hostPlatform.system}.blood_0_0_24;

  buildBloodTool =
    name:
    release.buildBloodPackage {
      pname = name;
      inherit (release) version;
      src = release.source;
      entry = "${name}.main";
      doCheck = false;
    };

  launchBloodBehindOriginalName =
    {
      originalName,
      originalPackage,
      bloodName,
      rejectionPrefixes,
      programRunningLongOption,
      programRunningShortOptions,
    }:
    let
      toCString = builtins.toJSON;
      toolHeader = pkgs.writeTextDir "tool.h" ''
        #define ORIGINAL_NAME ${toCString originalName}
        #define ORIGINAL_PATH ${toCString "${originalPackage}/bin/${originalName}"}
        #define BLOOD_NAME ${toCString bloodName}
        #define BLOOD_PATH ${toCString "${buildBloodTool bloodName}/bin/${bloodName}"}
        #define REJECTION_PREFIXES ${lib.concatMapStringsSep ", " toCString rejectionPrefixes}
        #define PROGRAM_RUNNING_LONG_OPTION ${toCString programRunningLongOption}
        #define PROGRAM_RUNNING_SHORT_OPTIONS ${toCString programRunningShortOptions}
      '';
    in
    pkgs.runCommandCC "${originalName}-behind-blood" { } ''
      mkdir -p $out/bin
      $CC -O2 -Wall -Wextra -Werror -I${toolHeader} ${./launcher/launcher.c} -o $out/bin/${originalName}
    '';
in
{
  home.packages = map lib.hiPrio [
    (launchBloodBehindOriginalName {
      originalName = "rg";
      originalPackage = pkgs.ripgrep;
      bloodName = "bgrep";
      rejectionPrefixes = [
        "bgrep: unrecognized "
        "bgrep: error parsing "
        "bgrep: regex: "
      ];
      programRunningLongOption = "--pre";
      programRunningShortOptions = "";
    })
    (launchBloodBehindOriginalName {
      originalName = "fd";
      originalPackage = pkgs.fd;
      bloodName = "bfd";
      rejectionPrefixes = [
        "error: "
        "bfd: regex: "
      ];
      programRunningLongOption = "--exec";
      programRunningShortOptions = "xX";
    })
  ];
}
