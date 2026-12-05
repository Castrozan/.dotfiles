{ pkgs, ... }:
let
  retentionDays = 7;
in
{
  systemd.user.services.trash-retention = {
    Unit.Description = "Empty trash items deleted more than ${toString retentionDays} days ago";
    Service = {
      Type = "oneshot";
      Nice = 19;
      IOSchedulingClass = "idle";
      ExecStart = "${pkgs.trash-cli}/bin/trash-empty -f ${toString retentionDays}";
    };
  };

  systemd.user.timers.trash-retention = {
    Unit.Description = "Empty old trash items daily";
    Timer = {
      OnCalendar = "daily";
      Persistent = true;
    };
    Install.WantedBy = [ "timers.target" ];
  };
}
