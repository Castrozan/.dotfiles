{
  pkgs,
  isDarwin,
  bloodProgram,
}:
let
  informationOptions = [
    "-h"
    "--help"
    "-V"
    "--version"
  ];
  countedRepeat = "*{[0-9,]*";
in
{
  rg = {
    original = "${pkgs.ripgrep}/bin/rg";
    replacement = bloodProgram "bgrep";
    argumentsForOriginal = informationOptions ++ [
      "--pre*"
      countedRepeat
    ];
    rejectionMessages = [
      "bgrep: unrecognized "
      "bgrep: error parsing "
      "bgrep: regex: "
    ];
  };

  fd = {
    original = "${pkgs.fd}/bin/fd";
    replacement = bloodProgram "bfd";
    argumentsForOriginal = informationOptions ++ [
      "--exec*"
      "-[xX]*"
      "-[!-]*[xX]*"
      countedRepeat
    ];
    rejectionMessages = [
      "error: "
      "bfd: regex: "
    ];
  };

  du = {
    original = if isDarwin then "/usr/bin/du" else "${pkgs.coreutils}/bin/du";
    replacement = bloodProgram "bdu";
    onlyWithOptions = [
      "-sh"
      "-hs"
      "-sk"
      "-ks"
      "-sm"
      "-ms"
    ];
    argumentsForOriginal = [ "*/" ];
    argumentsForOriginalUnderDecimalComma = [
      "-sh"
      "-hs"
    ];
    overlappingPathsForOriginal = true;
    rejectionMessages = [ "error: " ];
  };
}
