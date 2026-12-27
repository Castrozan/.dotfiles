{ pkgs, latest }:
let
  python = latest.python3.withPackages (pythonPackages: [ pythonPackages.yt-dlp ]);
in
pkgs.writeShellScriptBin "yt-dlp" ''
  export VIDEO_DOWNLOADER=${python}/bin/yt-dlp
  exec ${python}/bin/python3 ${./scripts/video_download.py} "$@"
''
