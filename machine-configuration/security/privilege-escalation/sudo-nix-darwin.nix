{ username, ... }:
{
  security.sudo.extraConfig = ''
    ${username} ALL=(ALL:ALL) NOPASSWD: ALL
  '';
}
