{
  config,
  inputs,
  pkgs,
  ...
}:
let
  personalRepositoryForge = "github";
  personalRepositoryRouting = import ./personal-repository-routing.nix personalRepositoryForge;
  gitMessageEditor = pkgs.writeShellScript "git-message-editor" ''
    exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/git-message-editor} "$@"
  '';
  personalRemotePatterns = [
    "**/[Cc]astrozan/**"
    "*:[Cc]astrozan/**"
  ];
  personalIdentity = {
    name = "Castrozan";
    email = "castro.lucas290@gmail.com";
  };
  fleetKernel = import ../fleet-kernel/fleet-kernel-package.nix { inherit config inputs pkgs; };
  replay = import ../replay/replay-package.nix { inherit inputs pkgs; };
in
{
  imports = [
    ./github-home-manager.nix
  ];

  home.packages = [
    pkgs.delta
    fleetKernel
    replay
  ];

  xdg.configFile."fleet-kernel/config.json".source = "${fleetKernel}/share/fleet-kernel/config.json";
  xdg.configFile."replay".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ../replay/settings
  );

  programs.git = {
    enable = true;
    lfs.enable = true;
    ignores = [
      ".claude-context"
      ".worktrees/"
      ".deep-work/"
      "HEARTBEAT.md"
      ".claude/settings.local.json"
      ".claude/worktrees/"
    ];
    includes = map (remotePattern: {
      condition = "hasconfig:remote.*.url:${remotePattern}";
      contents.user = personalIdentity;
    }) personalRemotePatterns;
    settings = {
      core = {
        pager = "delta --paging=never --detect-dark-light always";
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
