{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
{
  imports = [
    inputs.rex.homeManagerModules.default
    ./rex-hosts-home-manager.nix
    ./rex-key-bindings-home-manager.nix
  ];

  services.rex.enable = true;

  programs.rex.config = ''
    require("custom_actions")
    require("key_bindings")
    require("brex_client")
    require("hosts")
    require("claude_resume")
    rex.set("resume.trust.claude.flags.--model", { "drop", values = 1 })
    rex.set("resume.trust.claude.flags.--effort", { "drop", values = 1 })
    require("pi_resume")
  '';

  xdg.configFile."rex/brex_client.lua".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./program-configuration/brex_client.lua
  );

  home.activation = {
    reloadRexConfiguration = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
      run --silence ${lib.getExe config.services.rex.package} --autostart=false config reload || true
    '';
    installRexAgentSkillAndStartupHook =
      lib.hm.dag.entryAfter
        [
          "linkGeneration"
          "refreshHerdrAgentIntegrations"
          "seedClaudeSettingsAsMutableFile"
          "seedCodexConfigAsMutableFile"
        ]
        ''
          run ${lib.getExe config.services.rex.package} --autostart=false skill setup \
            --agent claude --agent codex --agent opencode --agent pi \
            || echo "Warning: Rex could not install its own agent skill and startup hook" >&2
        '';
  };
}
