{ lib, ... }:
let
  privateConfigRoot = ../../../private-configuration;
  rinPrivateConfigExists = builtins.pathExists privateConfigRoot;
in
{
  imports = [
    ../shared-darwin-home-manager.nix
  ]
  ++ lib.optionals rinPrivateConfigExists [
    "${privateConfigRoot}/machines/rin/clawde-agents"
  ]
    ++ lib.optionals rinPrivateConfigExists (
      builtins.filter (lib.hasSuffix ".nix") (
        lib.filesystem.listFilesRecursive (privateConfigRoot + "/machines/rin/claude")
      )
    )
  ++ lib.optional (builtins.pathExists ../../../private-configuration/machines/rin/cloudflare-tunnel-connector.nix) ../../../private-configuration/machines/rin/cloudflare-tunnel-connector.nix;

  custom.cockpitSessionBridge = {
    enable = true;
    tmuxEnumerationSocket = "";
    persistentSession.enable = false;
  };

  claude.requiredWorkspaceProfileName = "project";
}
