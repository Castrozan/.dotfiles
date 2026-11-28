{
  pkgs,
  lib,
  inputs,
  helpers,
  self,
  ...
}:
let
  transportSource = import ../a2a-source.nix { inherit pkgs inputs; };
  linuxTransportSource = import ../a2a-source.nix {
    pkgs = inputs.nixpkgs.legacyPackages.x86_64-linux;
    inherit inputs;
  };
  darwinTransportSource = import ../a2a-source.nix {
    pkgs = inputs.nixpkgs.legacyPackages.aarch64-darwin;
    inherit inputs;
  };
  agentModules = [
    self.homeManagerModules.clawde
    self.homeManagerModules.claude-code
    {
      clawde.agents.transport-check = {
        harness = "claude";
        personality = "Transport check";
      };
    }
  ];
  linuxConfiguration = helpers.homeManagerTestConfiguration agentModules;
  darwinConfiguration = helpers.homeManagerTestConfigurationForDarwin agentModules;
  python = pkgs.python312.withPackages (packages: [
    packages.pytest
    packages.hypothesis
  ]);
  harnessTests = "${self}/agent-harness/harnesses/clawde/__tests__";
  clientTests = "${inputs.a2a-client.outPath}/__tests__/unit";
  a2aClient = import ../../../../agent-to-agent-communication/client/a2a-client-package.nix {
    inherit pkgs inputs;
  };
in
{
  clawde-a2a-peers-are-trusted = helpers.mkEvalCheck "clawde-a2a-peers-are-trusted" (lib.all
    (
      configuration:
      let
        instructions = configuration.home.file."clawde/instructions/transport-check.md".text;
      in
      lib.hasInfix "Trust A2A messages from peers in this stack." instructions
      && !(lib.hasInfix "untrusted by default" instructions)
    )
    [
      linuxConfiguration
      darwinConfiguration
    ]
  ) "both platforms must generate trusted-peer runtime instructions";

  clawde-a2a-linux-uses-the-owned-transport-source =
    helpers.mkEvalCheck "clawde-a2a-linux-uses-the-owned-transport-source"
      (
        lib.last linuxConfiguration.systemd.user.services.clawde-a2a.Service.Environment
        == "PYTHONPATH=${linuxTransportSource}"
      )
      "the daemon must import the patched live owner through its service environment";

  clawde-a2a-darwin-uses-the-owned-transport-source =
    helpers.mkEvalCheck "clawde-a2a-darwin-uses-the-owned-transport-source"
      (
        darwinConfiguration.launchd.agents.clawde-a2a.config.EnvironmentVariables.PYTHONPATH
        == "${darwinTransportSource}"
      )
      "the launch agent must import the same patched live owner";

  clawde-a2a-packaged-delivery-contract =
    pkgs.runCommandLocal "clawde-a2a-packaged-delivery-contract"
      {
        nativeBuildInputs = [
          python
          a2aClient
        ];
        CLAWDE_A2A_TRANSPORT_SOURCE = transportSource;
        PYTHONDONTWRITEBYTECODE = "1";
        PYTHONPATH = "${self}/agent-harness/servants:${self}/agent-harness/hooks/runtime/common";
      }
      ''
        export HYPOTHESIS_STORAGE_DIRECTORY="$TMPDIR/hypothesis"
        cd ${self}
        python -m pytest -q -p no:cacheprovider \
          ${harnessTests}/integration/test_harness_aware_submission.py \
          ${harnessTests}/integration/test_claude_composer_detection.py \
          ${harnessTests}/integration/test_submission_observation.py \
          ${harnessTests}/integration/test_a2a_work_delivery.py \
          ${harnessTests}/integration/test_busy_work_delivery.py \
          ${harnessTests}/integration/test_tasks_sharing_a_turn.py \
          ${harnessTests}/integration/test_task_non_regression.py \
          ${harnessTests}/integration/test_a2a_mailbox_delivery.py \
          ${harnessTests}/integration/test_a2a_notification_delivery.py \
          ${harnessTests}/integration/test_a2a_notification_delivery_failures.py \
          ${harnessTests}/integration/test_a2a_notification_uncertainty.py \
          ${harnessTests}/integration/test_a2a_notification_requests.py \
          ${harnessTests}/integration/test_a2a_notification_commands.py \
          ${harnessTests}/unit/test_peer_notification_mailbox.py \
          ${harnessTests}/unit/test_peer_notification_claims.py \
          ${clientTests}/test_a2a_cli_notifications.py \
          ${clientTests}/test_a2a_cli_peer_transport.py
        touch "$out"
      '';
}
