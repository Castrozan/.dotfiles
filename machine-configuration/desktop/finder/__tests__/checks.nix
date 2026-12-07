{
  helpers,
  pkgs,
  lib,
  ...
}:
let
  inherit (helpers) mkEvalCheck;

  finderConfig = import ../finder-nix-darwin.nix;
  finderCustomPreferences = finderConfig.system.defaults.CustomUserPreferences."com.apple.finder";

  nixStoreFseventsIgnoreActivation =
    (import ../nix-store-fsevents-ignore-nix-darwin.nix { inherit lib; })
    .system.activationScripts.postActivation.text.content;
in
{
  macbook-finder-create-desktop-disabled = mkEvalCheck "macbook-finder-create-desktop-disabled" (
    !finderCustomPreferences.CreateDesktop
  ) "Finder CreateDesktop must be disabled to prevent Finder from managing the desktop layer";

  macbook-finder-imports-nix-store-fsevents-ignore =
    mkEvalCheck "macbook-finder-imports-nix-store-fsevents-ignore"
      (builtins.elem ../nix-store-fsevents-ignore-nix-darwin.nix finderConfig.imports)
      "The Finder module must import the Nix store fseventsd ignore marker so both Macs receive it";

  macbook-nix-store-fsevents-ignore-marker-created =
    mkEvalCheck "macbook-nix-store-fsevents-ignore-marker-created"
      (lib.hasInfix "/usr/bin/touch /nix/.fseventsd/ignore" nixStoreFseventsIgnoreActivation)
      "Activation must create /nix/.fseventsd/ignore so Finder stops resyncing the Nix store on every store change";

  macbook-nix-store-fsevents-no-log-marker-removed =
    mkEvalCheck "macbook-nix-store-fsevents-no-log-marker-removed"
      (lib.hasInfix "/bin/rm -f /nix/.fseventsd/no_log" nixStoreFseventsIgnoreActivation)
      "Activation must remove /nix/.fseventsd/no_log because it takes precedence over the ignore marker";
}
