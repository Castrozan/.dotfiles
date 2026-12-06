{
  config,
  lib,
  pkgs,
  username,
  ...
}:
let
  recoveryProgram = pkgs.writeText "pipewire-alsa-recovery.py" (
    builtins.readFile ./scripts/pipewire_alsa_recovery.py
  );
  resetHelper = pkgs.writeShellScript "reset-usb-sound-card" ''
    [[ "$1" =~ ^[0-9]+$ ]] || exit 64
    authorized="/sys/class/sound/card$1/device/../authorized"
    [[ -w "$authorized" ]] || exit 69
    echo 0 > "$authorized"
    echo 1 > "$authorized"
  '';
in
{
  systemd.user.services.pipewire-alsa-recovery = lib.mkIf config.services.pipewire.enable {
    description = "Recover PipeWire after persistent ALSA recovery failures";
    after = [ "pipewire.service" ];
    wantedBy = [ "default.target" ];
    unitConfig.ConditionUser = "!@system";
    path = [ pkgs.systemd ];
    serviceConfig = {
      ExecStart = "${pkgs.python312}/bin/python3 -P -u ${recoveryProgram} ${config.security.wrapperDir}/sudo -n ${resetHelper}";
      Restart = "on-failure";
      RestartSec = 5;
      MemoryMax = "64M";
    };
  };

  security.sudo.extraRules = lib.mkIf config.services.pipewire.enable [
    {
      users = [ username ];
      commands = [
        {
          command = "${resetHelper}";
          options = [ "NOPASSWD" ];
        }
      ];
    }
  ];
}
