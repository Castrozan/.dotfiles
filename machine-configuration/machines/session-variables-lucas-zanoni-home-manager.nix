{
  config,
  pkgs,
  lib,
  isDarwin,
  ...
}:
{
  home.sessionPath = lib.optionals isDarwin [
    "/run/current-system/sw/bin"
    "/nix/var/nix/profiles/default/bin"
    "/usr/bin"
    "/bin"
  ];

  home.sessionVariables = {
    CHROME_BIN = "${config.home.profileDirectory}/bin/chromium";
    OBSIDIAN_HOME = "$HOME/vault";
    EDITOR = "code";
    TZDIR = "${pkgs.tzdata}/share/zoneinfo";
    LANG = "en_US.UTF-8";
  };
}
