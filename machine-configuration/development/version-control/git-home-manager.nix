{
  config,
  inputs,
  hostname,
  pkgs,
  ...
}:
let
  personalRepositoryForge = "github";
  personalRepositoryRouting = import ./personal-repository-routing.nix personalRepositoryForge;
  gitMessageEditor = pkgs.writeShellScript "git-message-editor" (
    builtins.readFile ./scripts/git-message-editor
  );
  personalRemotePatterns = [
    "**/[Cc]astrozan/**"
    "*:[Cc]astrozan/**"
  ];
  personalIdentity = {
    name = "Castrozan";
    email = "castro.lucas290@gmail.com";
  };
  guardPersonalHistory = pkgs.writeShellScript "guard-personal-history" ''
    export PATH="${pkgs.git}/bin:$PATH"
    export PYTHONPATH="${../../../agent-harness/hooks/runtime/pre-tool-use/prohibited-words-guard}"
    exec ${pkgs.python312}/bin/python3 ${../../../repository/git-hooks/personal-history}/guard_personal_history.py "$@"
  '';
  fleetKernel = import ../fleet-kernel/fleet-kernel-package.nix { inherit config inputs pkgs; };
in
{
  imports = [
    inputs.commit-provenance.homeManagerModules.default
    ./github-home-manager.nix
  ];

  programs.commit-provenance = {
    machineName = hostname;
    sessionControlPythonPath = ../../../agent-harness/session-control;
  };

  home.packages = [
    pkgs.delta
    fleetKernel
  ];

  xdg.configFile."fleet-kernel/config.json".source = "${fleetKernel}/share/fleet-kernel/config.json";

  home.file = {
    ".githooks/commit-msg" = {
      source = pkgs.writeShellScript "commit-msg" ''
        ${pkgs.bash}/bin/sh ${../../../repository/git-hooks/scope-commit.sh} "$1" || exit 1
        exec ${guardPersonalHistory} commit-msg "$1"
      '';
      executable = true;
    };
    ".githooks/pre-push" = {
      source = pkgs.writeShellScript "pre-push" ''
        pushed_references="$(cat; printf .)"
        printf '%s' "''${pushed_references%.}" | ${guardPersonalHistory} pre-push "$@" || exit 1
        printf '%s' "''${pushed_references%.}" | ${fleetKernel}/bin/fleet-kernel push "$@"
        [ "$?" -ne 1 ]
      '';
      executable = true;
    };
    ".githooks/post-checkout" = {
      source = ../../../repository/git-hooks/keep-worktree-inside-repository.sh;
      executable = true;
    };
  };

  programs.git = {
    enable = true;
    ignores = [
      ".claude-context"
      ".worktrees/"
      ".deep-work/"
    ];
    includes = map (remotePattern: {
      condition = "hasconfig:remote.*.url:${remotePattern}";
      contents.user = personalIdentity;
    }) personalRemotePatterns;
    settings = {
      core = {
        pager = "delta --paging=never --detect-dark-light always";
        hooksPath = "~/.githooks";
        editor = "${gitMessageEditor}";
      };
      interactive.diffFilter = "delta --color-only --paging=never --detect-dark-light always";
      delta = {
        navigate = false;
        line-numbers = true;
        syntax-theme = "Monokai Extended";
        dark = true;
      };
      diff.context = 5;
      url = personalRepositoryRouting;
    };
  };
}
