{
  config,
  lib,
  pkgs,
  inputs,
  hostname,
  ...
}:
let
  agentHarness = ../../../agent-harness;
  agentToAgentClient = agentHarness + "/agent-to-agent-communication/client";
  chromeForTesting = import ../../browsers/chrome/chrome-for-testing-package.nix { inherit pkgs; };
  rebuildSafeLaunchAgentLibrary =
    import ../../operating-system/launchd/rebuild-safe-launch-agent-library.nix
      { inherit config lib pkgs; };
in
{
  imports = [ inputs.avatar.homeManagerModules.default ];

  services.avatar = {
    enable = true;
    rustPackage = import ./avatar-prebuilt-package.nix { inherit pkgs inputs; };
    hostName = hostname;
    topology = {
      host = "chise";
      machines = [
        "chise"
        "kira"
        "rin"
      ];
    };
    servantRoster = agentHarness + "/servants/roster.txt";
    herdrPackage = inputs.herdr.packages.${pkgs.stdenv.hostPlatform.system}.default;
    a2aPackage = import (agentToAgentClient + "/a2a-client-package.nix") { inherit pkgs inputs; };
    speechPackage = inputs.agent-api.packages.${pkgs.stdenv.hostPlatform.system}.media-speech;
    mac = {
      browserApplication = "${chromeForTesting}/lib/Google Chrome for Testing.app";
      launchAgent = rebuildSafeLaunchAgentLibrary.mkRebuildSafeLaunchAgent;
    };
  };
}
