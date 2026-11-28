{
  pkgs,
  lib,
  helpers,
  inputs,
  ...
}:
let
  source = import ../. {
    inherit pkgs lib inputs;
    hostname = "test";
    homeDirectory = "/home/test";
    chromePackage = pkgs.google-chrome;
    componentSkillSourceDirectoryByName = import ../../interactive-skill-catalog/component-skills.nix {
      inherit inputs;
    };
    isDarwin = false;
  };
  bundle = (import ../../../plugin-distribution { inherit pkgs; }).buildPlugin {
    inherit source;
    opencodeDataRoot = "/home/test/.local/state/agent-plugins/opencode";
  };
  servers = import ../mcp-servers.nix {
    inherit pkgs;
  };
  desktopPackages = (import ../../skills/workstation/desktop/install { inherit pkgs; }).packages;
  skillCatalog = import ../../interactive-skill-catalog/interactive-agent-skills.nix {
    inherit pkgs;
    hostname = "test";
    componentSkillSourceDirectoryByName = import ../../interactive-skill-catalog/component-skills.nix {
      inherit inputs;
    };
  };
  avatarPluginShipsItsSkillOnce =
    builtins.all (manifest: builtins.pathExists "${inputs.avatar}/${manifest}") [
      "plugin.json"
      ".claude-plugin/plugin.json"
      ".claude-plugin/marketplace.json"
      ".codex-plugin/plugin.json"
      "skills/avatar/SKILL.md"
    ]
    && !(builtins.elem "avatar" skillCatalog.allSkillNames);
  avatarPluginRoot = inputs.avatar.outPath;
  readAvatarManifest =
    manifest: builtins.fromJSON (builtins.readFile "${avatarPluginRoot}/${manifest}");
  onlyKeysFrom =
    allowedKeys: attributes:
    builtins.all (key: builtins.elem key allowedKeys) (builtins.attrNames attributes);
  manifestMetadataKeys = [
    "name"
    "description"
    "version"
    "license"
    "repository"
    "homepage"
    "keywords"
    "author"
  ];
  componentLocationsAnyHarnessLoads = [
    "commands"
    "agents"
    "hooks"
    "themes"
    "output-styles"
    "monitors"
    "workflows"
    ".mcp.json"
    "mcp.json"
    ".lsp.json"
  ];
  avatarPluginCarriesOnlySkills =
    !(builtins.any (
      location: builtins.pathExists "${avatarPluginRoot}/${location}"
    ) componentLocationsAnyHarnessLoads)
    && onlyKeysFrom (manifestMetadataKeys ++ [ "$schema" ]) (readAvatarManifest "plugin.json")
    && onlyKeysFrom (manifestMetadataKeys ++ [ "skills" ]) (
      readAvatarManifest ".claude-plugin/plugin.json"
    )
    && onlyKeysFrom (
      manifestMetadataKeys
      ++ [
        "skills"
        "interface"
      ]
    ) (readAvatarManifest ".codex-plugin/plugin.json")
    && builtins.all (onlyKeysFrom [
      "name"
      "description"
      "source"
      "version"
    ]) (readAvatarManifest ".claude-plugin/marketplace.json").plugins;
in
{
  production-plugin-desktop-platform =
    helpers.mkEvalCheck "production-plugin-desktop-platform"
      (desktopPackages != [ ] && servers ? desktop-computer-use == pkgs.stdenv.hostPlatform.isDarwin)
      "The desktop runtime must be present on macOS and Linux, with the desktop MCP served only on macOS";

  production-plugin-wellput-consumption =
    pkgs.runCommand "production-plugin-wellput-consumption" { }
      ''
        XDG_STATE_HOME="$TMPDIR/wellput-consumer-state" \
          ${pkgs.python312}/bin/python3 ${./verify-wellput-consumption.py} ${bundle}
          touch "$out"
      '';

  production-plugin-leaves-avatar-to-its-own-plugin =
    helpers.mkEvalCheck "production-plugin-leaves-avatar-to-its-own-plugin"
      avatarPluginShipsItsSkillOnce
      "The avatar skill reaches every harness as the avatar flake's own plugin, so the pinned source must carry its Agent Plugins, Claude and Codex manifests and the skill, and the dotfiles catalog must not carry a second copy";

  production-plugin-avatar-carries-only-skills =
    helpers.mkEvalCheck "production-plugin-avatar-carries-only-skills" avatarPluginCarriesOnlySkills
      "Claude, Codex, OpenCode, Pi and Hermes enable the avatar plugin in every session, unattended clawde agents and Discord bot profiles included, so its pinned source may ship skills alone: no hook, command, agent, theme, output style, monitor, workflow, MCP or LSP location at its root, and no component key in its Agent Plugins, Claude, Codex or marketplace manifests";

  production-plugin-artifact-preservation =
    pkgs.runCommand "production-plugin-artifact-preservation" { }
      ''
        ${pkgs.python312}/bin/python3 ${./verify-production-bundle.py} ${bundle}
        touch "$out"
      '';
}
