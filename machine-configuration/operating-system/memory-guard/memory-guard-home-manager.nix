{ lib, ... }:
{
  programs.bash.bashrcExtra = lib.mkAfter ''
    if [[ $- != *i* && $SHLVL == 1 && -n $SSH_CONNECTION && -z $BASH_ENV && -n $BASH_EXECUTION_STRING ]]; then
      "$SHELL" -c "$BASH_EXECUTION_STRING" "$0" "$@"
      ssh_command_status=$?
      ((ssh_command_status == 137)) && cat "/var/run/memory-guard/$$" >&2 2>/dev/null
      exit "$ssh_command_status"
    fi
  '';
}
