{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "agenix-edit" (builtins.readFile ./scripts/agenix-edit))
    (pkgs.writeShellScriptBin "agenix-edit-phone" (builtins.readFile ./scripts/agenix-edit-phone))
    (pkgs.writeShellScriptBin "lucaszanoni-web-production-secrets" ''
      exec ${pkgs.python312}/bin/python3 ${./scripts/lucaszanoni_web_production_secrets.py} \
        --age-binary ${pkgs.age}/bin/age \
        --github-binary ${pkgs.gh}/bin/gh \
        --bundle-file ${../../../secrets/infrastructure/lucaszanoni-web-production-github-secrets.age} \
        --chise-connector-file ${../../../secrets/infrastructure/chise-session-connector-credentials.age} \
        --kira-connector-file ${../../../secrets/infrastructure/kira-session-connector-credentials.age} \
        --rin-connector-file ${../../../secrets/infrastructure/rin-session-connector-credentials.age} \
        --ingest-producer-file ${../../../secrets/credentials/usage-reporting/ingest-producer-secret.age} \
        "$@"
    '')
  ];
}
