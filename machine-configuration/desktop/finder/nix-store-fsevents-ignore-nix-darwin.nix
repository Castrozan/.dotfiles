{ lib, ... }:
{
  system.activationScripts.postActivation.text = lib.mkAfter ''
    echo "marking the Nix store volume as ignored by fseventsd..." >&2
    /bin/mkdir -p /nix/.fseventsd
    /bin/rm -f /nix/.fseventsd/no_log
    /usr/bin/touch /nix/.fseventsd/ignore
  '';
}
