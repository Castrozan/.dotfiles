{ pkgs, inputs }:
inputs.herdr.packages.${pkgs.stdenv.hostPlatform.system}.default.overrideAttrs (previous: {
  prePatch = (previous.prePatch or "") + ''
    cp -r ${inputs.herdr}/tests tests
    cp ${inputs.herdr}/distribution/latest.json distribution/latest.json
    chmod -R u+w tests distribution
  '';
  patches = (previous.patches or [ ]) ++ [
    ./patches/agent-restart-and-exit.patch
    ./patches/codex-service-children-detection.patch
    ./patches/process-written-tab-titles.patch
    ./patches/focused-tab-accent-contrast.patch
    ./patches/inline-single-row-scroll.patch
  ];
  doCheck = true;
  dontUseCargoParallelTests = true;
  cargoTestFlags = [
    "--bin"
    "herdr"
  ];
  checkFlags = [
    "lifecycle"
    "identify_agent_in_job"
    "tab_labels"
    "label_precedence"
    "accent_contrast"
    "page_keys"
    "keyboard_transparency_conformance"
    "advertised_client_shell_method_shapes"
  ];
})
