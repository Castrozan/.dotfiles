let
  secret = name: file: { inherit name file; };
  botIdentitiesNeverDelete = import ../../../secrets/bot-identities-never-delete.nix;
  neverDeletedBotToken =
    platform: botName:
    let
      tokenName = "${platform}-bot-token-${botName}";
      tokenFile = ../../../secrets/bot-tokens + "/${platform}/${tokenName}.age";
    in
    if builtins.pathExists tokenFile then
      secret "bot-tokens/${tokenName}" tokenFile
    else
      throw "secrets/bot-tokens/${platform}/${tokenName}.age is missing. The ${platform} bot ${botName} is registered under that name and its token outlives any agent that used it, so restore the file from git history.";
in
map (neverDeletedBotToken "discord") botIdentitiesNeverDelete.discord
++ map (neverDeletedBotToken "telegram") botIdentitiesNeverDelete.telegram
++ [
  (secret "credentials/glab-token" ../../../secrets/credentials/glab-token.age)
  (secret "credentials/gitlab-com-token" ../../../secrets/credentials/gitlab-com-token.age)
  (secret "credentials/github-com-token" ../../../secrets/credentials/github-com-token.age)
  (secret "credentials/jira-api-token" ../../../secrets/credentials/jira-api-token.age)
  (secret "api-keys/artificial-analysis-api-key" ../../../secrets/api-keys/artificial-analysis-api-key.age)
  (secret "api-keys/brave-api-key" ../../../secrets/api-keys/brave-api-key.age)
  (secret "api-keys/deepgram-api-key" ../../../secrets/api-keys/deepgram-api-key.age)
  (secret "api-keys/elevenlabs-api-key" ../../../secrets/api-keys/elevenlabs-api-key.age)
  (secret "api-keys/gemini-api-key" ../../../secrets/api-keys/gemini-api-key.age)
  (secret "api-keys/klipy-api-key" ../../../secrets/api-keys/klipy-api-key.age)
  (secret "api-keys/nvidia-api-key" ../../../secrets/api-keys/nvidia-api-key.age)
  (secret "api-keys/opencode-api-key" ../../../secrets/api-keys/opencode-api-key.age)
  (secret "api-keys/openai-api-key" ../../../secrets/api-keys/openai-api-key.age)
  (secret "api-keys/todoist-api-token" ../../../secrets/api-keys/todoist-api-token.age)
  (secret "credentials/torbox-api-key" ../../../secrets/credentials/media/torbox-api-key.age)
  (secret "infrastructure/telegram-ids" ../../../secrets/infrastructure/telegram-ids.age)
  (secret "infrastructure/ssh-hosts" ../../../secrets/infrastructure/ssh-hosts.age)
  (secret "credentials/x-username" ../../../secrets/credentials/x/x-username.age)
  (secret "credentials/x-email" ../../../secrets/credentials/x/x-email.age)
  (secret "credentials/x-password" ../../../secrets/credentials/x/x-password.age)
  (secret "credentials/x-cookies" ../../../secrets/credentials/x/x-cookies.age)
  (secret "discord-channels/discord-channels-monster" ../../../secrets/discord-channels/discord-channels-monster.age)
  (secret "credentials/obsidian-headless-auth-token" ../../../secrets/credentials/obsidian/obsidian-headless-auth-token.age)
  (secret "credentials/obsidian-headless-sync-config" ../../../secrets/credentials/obsidian/obsidian-headless-sync-config.age)
  (secret "infrastructure/gpg-private-key" ../../../secrets/infrastructure/gpg-private-key.age)
  (secret "credentials/home-assistant-token" ../../../secrets/credentials/home-assistant-token.age)
  (secret "credentials/gardas-a2a-webhook-url" ../../../secrets/credentials/gardas/gardas-a2a-webhook-url.age)
  (secret "credentials/gardas-a2a-webhook-secret" ../../../secrets/credentials/gardas/gardas-a2a-webhook-secret.age)
  (secret "infrastructure/home-router-admin-credentials" ../../../secrets/infrastructure/home-router-admin-credentials.age)
  (secret "infrastructure/tailscale-chise-share-link" ../../../secrets/infrastructure/tailscale-chise-share-link.age)
  (secret "credentials/google-totp-secret" ../../../secrets/credentials/google-totp-secret.age)
  (secret "credentials/gcp-usage-uploader-key" ../../../secrets/credentials/usage-reporting/gcp-usage-uploader-key.age)
  (secret "credentials/ingest-producer-secret" ../../../secrets/credentials/usage-reporting/ingest-producer-secret.age)
  (secret "credentials/bitwarden-client-id" ../../../secrets/credentials/bitwarden/bitwarden-client-id.age)
  (secret "credentials/bitwarden-client-secret" ../../../secrets/credentials/bitwarden/bitwarden-client-secret.age)
  (secret "credentials/bitwarden-master-password" ../../../secrets/credentials/bitwarden/bitwarden-master-password.age)
  (secret "infrastructure/kira-session-connector-credentials" ../../../secrets/infrastructure/kira-session-connector-credentials.age)
  (secret "infrastructure/rin-session-connector-credentials" ../../../secrets/infrastructure/rin-session-connector-credentials.age)
]
