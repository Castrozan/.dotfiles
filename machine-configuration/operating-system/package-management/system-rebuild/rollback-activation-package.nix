{ pkgs }:
pkgs.writeShellScript "rollback-activation" ''
  export DEPLOY_RS_ACTIVATOR=${pkgs.deploy-rs}/bin/activate
  exec ${pkgs.python312}/bin/python3 ${./scripts/rollback-activation}/rollback_activation.py "$@"
''
