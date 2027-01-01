{ config, pkgs, ... }:
let
  logPath = "${config.home.homeDirectory}/Library/Logs/agent-log-compression.log";
  compressSettledLogs = pkgs.writeShellApplication {
    name = "compress-settled-agent-logs";
    text = ''
      export LC_ALL=C
      work="$(/usr/bin/mktemp -d)"
      trap '/bin/rm -rf "$work"' EXIT
      roots=()
      for root in "$HOME/.claude/projects" "$HOME/.codex/sessions" "$HOME/clawde/harness-home"; do
        [ ! -d "$root" ] || roots+=("$root")
      done
      [ "''${#roots[@]}" -gt 0 ] || exit 0
      /usr/bin/find "''${roots[@]}" -type f -name '*.jsonl' -size +8 -mtime +1 ! -flags +compressed -print \
        | /usr/bin/sort >"$work/settled"
      /usr/sbin/lsof -u "$(/usr/bin/id -u)" -Fn >"$work/lsof" 2>/dev/null || true
      [ -s "$work/lsof" ] || { echo "cannot tell which logs are open; compressed nothing" >&2; exit 1; }
      /usr/bin/sed -n 's/^n//p' "$work/lsof" | /usr/bin/sort -u >"$work/open"
      /usr/bin/comm -23 "$work/settled" "$work/open" >"$work/files"
      /usr/bin/tr '\n' '\0' <"$work/files" \
        | /usr/bin/xargs -0 -n 200 ${pkgs.applesauce}/bin/applesauce compress --verify --quiet
      echo "$(/bin/date '+%F %T') compressed up to $(/usr/bin/wc -l <"$work/files") settled logs"
    '';
  };
in
{
  launchd.agents.agent-log-compression = {
    enable = true;
    config = {
      Label = "com.dotfiles.agent-log-compression";
      ProgramArguments = [ "${compressSettledLogs}/bin/compress-settled-agent-logs" ];
      RunAtLoad = false;
      StartCalendarInterval = [
        {
          Weekday = 0;
          Hour = 13;
          Minute = 0;
        }
      ];
      ProcessType = "Background";
      LowPriorityIO = true;
      Nice = 19;
      StandardOutPath = logPath;
      StandardErrorPath = logPath;
    };
  };
}
