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
  chromeGlobalLauncher = import ../../browsers/chrome/chrome-global-launcher.nix { inherit pkgs; };
  rebuildSafeLaunchAgentLibrary =
    import ../../operating-system/launchd/rebuild-safe-launch-agent-library.nix
      { inherit config lib pkgs; };
in
{
  imports = [ inputs.avatar.homeManagerModules.default ];

  home.extraDependencies = config.services.avatar.rustPackage.rebuildInputs;

  services.avatar = {
    enable = true;
    rustPackage = import ./avatar-package.nix { inherit pkgs inputs; };
    hostName = hostname;
    topology = {
      machines = import ../../machines/fleet-machines.nix;
    };
    servantRoster = agentHarness + "/servants/roster.txt";
    pieces = {
      speechFeatures = "blood";
      voiceActivity = "blood";
    };
    voice.listenOnlyTo = [ "Lucas" ];
    voice.agentLanguage = "english";
    focusProvider = if pkgs.stdenv.hostPlatform.isDarwin then "rex" else "herdr";
    focusPackage =
      if pkgs.stdenv.hostPlatform.isDarwin then
        pkgs.writeShellScriptBin "rex-focused-session" ''
          exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ../../terminal/workspace-manager/rex/scripts/open_rex_window_on_focused_session.py} --print-focused-session
        ''
      else
        inputs.herdr.packages.${pkgs.stdenv.hostPlatform.system}.default;
    a2aPackage = import (agentToAgentClient + "/a2a-client-package.nix") { inherit pkgs; };
    speechPackage = inputs.agent-api.packages.${pkgs.stdenv.hostPlatform.system}.media-speech;
    meeting.browserDirectory = "${config.home.homeDirectory}/${chromeGlobalLauncher.chromeGlobalUserDataDirectoryRelativeToHome}";
    mac = {
      browserApplication = "${chromeForTesting}/lib/Google Chrome for Testing.app";
      launchAgent = rebuildSafeLaunchAgentLibrary.mkRebuildSafeLaunchAgent;
    };
  };
}
