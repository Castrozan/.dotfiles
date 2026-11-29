{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "agenix-edit" (builtins.readFile ./scripts/agenix-edit))
    (pkgs.writeShellScriptBin "agenix-edit-phone" (builtins.readFile ./scripts/agenix-edit-phone))
    (pkgs.writeShellScriptBin "lucaszanoni-web-production-secrets" ''
      exec ${pkgs.python312}/bin/python3 ${./scripts/lucaszanoni_web_production_secrets}/lucaszanoni_web_secrets_command.py \
        --age-binary ${pkgs.age}/bin/age \
        --github-binary ${pkgs.gh}/bin/gh \
        --secrets-directory ${../../../secrets} \
        "$@"
    '')
  ];
}
