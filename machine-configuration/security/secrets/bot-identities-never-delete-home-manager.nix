{ config, lib, ... }:
let
  botIdentitiesNeverDelete = {
    discord = [
      "claude"
      "clever"
      "golden"
      "jarvis"
      "jenny"
      "monster"
      "robson"
      "silver"
    ];
    telegram = [
      "clever"
      "golden"
      "jarvis"
      "jenny"
      "monster"
      "robson"
      "silver"
    ];
  };

  encryptionRules = import ../../../secrets/secrets.nix;

  botTokenIsNeverDeleted =
    platform: botName:
    let
      tokenName = "${platform}-bot-token-${botName}";
      encryptedTokenPath = "bot-tokens/${platform}/${tokenName}.age";
    in
    {
      assertion =
        config.age.secrets ? "bot-tokens/${tokenName}" && encryptionRules ? ${encryptedTokenPath};
      message = "The ${platform} bot ${botName} is registered under that name and its token outlives any agent that used it. Restore secrets/${encryptedTokenPath}, its rule in secrets/secrets.nix and its entry in public-secret-sources.nix from git history.";
    };
in
{
  assertions = lib.concatLists (
    lib.mapAttrsToList (
      platform: botNames: map (botTokenIsNeverDeleted platform) botNames
    ) botIdentitiesNeverDelete
  );
}
