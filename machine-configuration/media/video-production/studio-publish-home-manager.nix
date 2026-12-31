{
  config,
  lib,
  pkgs,
  ...
}:
let
  library = "${config.home.homeDirectory}/Movies/video-library";
  log = "${config.home.homeDirectory}/Library/Logs/studio-publish.log";
  studioPublish = pkgs.writeShellScriptBin "studio-publish" ''
    export PATH=${
      lib.makeBinPath [
        pkgs.git
        pkgs.openssh
        pkgs.ffmpeg
      ]
    }:/usr/bin:/bin
    exec ${pkgs.python312}/bin/python3 -B ${lib.escapeShellArg "${library}/sessions/showcase/publish.py"}
  '';
  rebuildSafeLaunchAgentLibrary =
    import ../../operating-system/launchd/rebuild-safe-launch-agent-library.nix
      { inherit config lib pkgs; };
in
lib.mkMerge [
  { home.packages = [ studioPublish ]; }
  (rebuildSafeLaunchAgentLibrary.mkRebuildSafeLaunchAgent {
    name = "studio-publish";
    label = "com.dotfiles.studio-publish";
    package = studioPublish;
    executableName = "studio-publish";
    serviceConfig = {
      RunAtLoad = true;
      WatchPaths = [ "${library}/.git/logs/refs/heads/main" ];
      StartInterval = 3600;
      ProcessType = "Background";
      LowPriorityIO = true;
      Nice = 19;
      StandardOutPath = log;
      StandardErrorPath = log;
    };
  })
]
