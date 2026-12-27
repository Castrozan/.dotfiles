{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "agenix-edit" ''
      exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/agenix-edit} "$@"
    '')
    (pkgs.writeShellScriptBin "lucaszanoni-web-production-secrets" ''
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/lucaszanoni_web_production_secrets/lucaszanoni_web_secrets_command.py} \
        --age-binary ${pkgs.age}/bin/age \
        --github-binary ${pkgs.gh}/bin/gh \
        --secrets-directory ${../../../secrets} \
        "$@"
    '')
  ];
}
