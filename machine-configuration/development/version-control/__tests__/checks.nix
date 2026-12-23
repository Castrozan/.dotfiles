{
  helpers,
  lib,
  ...
}:
let
  inherit (helpers) mkEvalCheck;
  configuration = helpers.homeManagerTestConfiguration [ ../lazygit-home-manager.nix ];
  gitConfiguration = helpers.homeManagerTestConfiguration [ ../git-home-manager.nix ];
  gitCoreSettings = gitConfiguration.programs.git.settings.core;
  personalRepositoryRouting = import ../personal-repository-routing.nix;
  routesEveryRepository =
    forge: expectedTargets:
    let
      routing = personalRepositoryRouting forge;
    in
    builtins.attrNames routing == expectedTargets
    && lib.all (
      target:
      builtins.length routing.${target}.insteadOf == 3
      && !(builtins.elem target routing.${target}.insteadOf)
    ) expectedTargets;
in
{
  domain-dev-lazygit-enabled =
    mkEvalCheck "domain-dev-lazygit-enabled" configuration.programs.lazygit.enable
      "lazygit should be enabled";

  domain-dev-lazygit-ships-review-changes-launcher =
    mkEvalCheck "domain-dev-lazygit-ships-review-changes-launcher"
      (builtins.any (package: lib.getName package == "review-changes") configuration.home.packages)
      "the lazygit module should install the review-changes launcher the herdr review key runs";

  domain-dev-lazygit-pagers-cycle-unified-then-side-by-side =
    mkEvalCheck "domain-dev-lazygit-pagers-cycle-unified-then-side-by-side"
      (
        let
          pagerCommands = map (
            pagerEntry: pagerEntry.pager
          ) configuration.programs.lazygit.settings.git.pagers;
        in
        builtins.length pagerCommands == 2
        && lib.all (lib.hasPrefix "delta ") pagerCommands
        && !(lib.hasInfix "--side-by-side" (builtins.elemAt pagerCommands 0))
        && lib.hasSuffix "--side-by-side" (builtins.elemAt pagerCommands 1)
      )
      "lazygit should render diffs through delta, unified first and side-by-side on the pager cycle key";

  domain-dev-lazygit-copies-through-terminal-clipboard-escape =
    mkEvalCheck "domain-dev-lazygit-copies-through-terminal-clipboard-escape"
      (
        let
          copyCommand = configuration.programs.lazygit.settings.os.copyToClipboardCmd;
        in
        lib.hasInfix "]52;c;" copyCommand && lib.hasSuffix "> /dev/tty" copyCommand
      )
      "lazygit should copy through the OSC 52 terminal escape so the attached terminal owns the clipboard, independent of the display environment lazygit was launched with";

  domain-dev-git-editor-is-the-terminal-gated-launcher =
    mkEvalCheck "domain-dev-git-editor-is-the-terminal-gated-launcher"
      (lib.hasSuffix "git-message-editor" gitCoreSettings.editor)
      "core.editor should be the launcher gated on an attached terminal, never a bare GUI editor";

  domain-dev-personal-remotes-select-the-personal-identity =
    mkEvalCheck "domain-dev-personal-remotes-select-the-personal-identity"
      (
        let
          inherit (gitConfiguration.programs.git) includes;
        in
        includes != [ ]
        && lib.all (
          include:
          lib.hasPrefix "hasconfig:remote.*.url:" include.condition
          && include.contents.user.name == "Castrozan"
        ) includes
        && gitConfiguration.home.file ? ".githooks/pre-push"
      )
      "a Castrozan remote selects the Castrozan identity on every machine and pushes pass the history guard";

  domain-dev-personal-repositories-select-github =
    mkEvalCheck "domain-dev-personal-repositories-select-github"
      (routesEveryRepository "github" [
        "git@github.com:Castrozan/.dotfiles.git"
        "git@github.com:Castrozan/dotfiles-private.git"
        "git@github.com:Castrozan/zanoni-system.git"
      ])
      "GitHub selection routes every personal repository's other SSH and HTTPS aliases to GitHub";

  domain-dev-personal-repositories-select-gitlab =
    mkEvalCheck "domain-dev-personal-repositories-select-gitlab"
      (routesEveryRepository "gitlab" [
        "git@gitlab.com:Castrozan/dotfiles-private.git"
        "git@gitlab.com:Castrozan/dotfiles.git"
        "git@gitlab.com:Castrozan/zanoni-system.git"
      ])
      "GitLab selection routes every personal repository's other SSH and HTTPS aliases to GitLab";
}
