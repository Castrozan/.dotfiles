{
  imports = [
    ./local-lint/local-lint-home-manager.nix
    ../../../agent-harness/quality/evaluations/agent-evaluations-home-manager.nix
    ../../../agent-harness/quality/skill-usage/skill-usage-home-manager.nix
    ../../../agent-harness/quality/session-latency/session-latency-home-manager.nix
    ./benchmark-home-manager.nix
    ./nightly-deep-test-tiers-home-manager.nix
    ./testing-tools-home-manager.nix
  ];
}
