{
  pkgs,
  lib,
  inputs,
  config,
  ...
}:
let
  herdrPackage = import ./herdr-package.nix { inherit pkgs inputs; };
  herdrClientTools = import ./packages/herdr-client-package.nix {
    inherit pkgs herdrPackage;
  };
  herdrCore = import ./packages/herdr-core-package.nix { inherit pkgs; };

  selectedTheme = import ../../../desktop/appearance/theming/selected-theme.nix;

  renderedHerdrConfig = pkgs.writeText "herdr-config.toml" (
    lib.replaceStrings [ "@herdr_accent@" ] [ selectedTheme.accentHex ] (
      builtins.readFile ./program-configuration/config.toml
    )
  );
in
{
  imports = [
    ./agent-resume/herdr-agent-resume-home-manager.nix
    ./annotation/herdr-annotate-home-manager.nix
    ./herdr-pace-home-manager.nix
    ./herdr-config-mutable-home-manager.nix
    ./herdr-service-home-manager.nix
    ./scripts/herdr_core_bridge/herdr-core-bridge-home-manager.nix
    ./herdr-opencode-home-manager.nix
  ];

  home = {
    packages = [
      herdrClientTools.package
      herdrCore
    ];

    file = {
      ".config/herdr/config.toml.nix-source".source = renderedHerdrConfig;
      ".local/bin/herdr-core".source = "${herdrCore}/bin/herdr-core";
      ".local/bin/hc".source = "${herdrCore}/bin/herdr-core";
    };

    activation = {
      reloadHerdrAfterConfigSeed =
        lib.hm.dag.entryAfter
          [
            "seedHerdrConfigAsMutableFile"
          ]
          ''
            ${herdrClientTools.package}/bin/herdr server reload-config >/dev/null 2>&1 || true
          '';

      refreshHerdrAgentIntegrations =
        lib.hm.dag.entryAfter
          [
            "linkGeneration"
            "seedCodexConfigAsMutableFile"
          ]
          ''
            run ${herdrPackage}/bin/herdr integration install codex
            ${lib.optionalString (config ? hermes) ''
              run mkdir -p "$HOME/.hermes"
              run ${herdrPackage}/bin/herdr integration install hermes
            ''}
          '';

      retainRunningHerdrPackage = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
        run ${herdrClientTools.selector}/bin/select-herdr-client retain-running ${herdrPackage}/bin/herdr
      '';
    };
  };
}
