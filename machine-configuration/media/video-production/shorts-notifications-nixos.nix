{
  config,
  pkgs,
  username,
  ...
}:
let
  notifier = pkgs.writeShellScript "shorts-publication-email" ''
    export PYTHONPATH=${../../../tools/shorts-automation/scripts}
    exec ${pkgs.python312}/bin/python3 -m shorts_notifications
  '';
in
{
  systemd.services.shorts-publication-email = {
    description = "Email verified Shorts links with durable delivery deduplication";
    environment.SHORTS_CHANNELS = builtins.toJSON [
      {
        channel_id = "UC6Vso0wnLrqyf60Nn-rrpfw";
        state_directory = "${config.users.users.${username}.home}/clawde/shorts";
        hours = [
          9
          15
          21
        ];
      }
      {
        channel_id = "UCLiKtOUCPXvhhV1CdFGcv0w";
        state_directory = "${config.users.users.${username}.home}/clawde/shorts-deadpan";
        hours = [ 12 ];
      }
      {
        channel_id = "UCbt-A7P5xYQmeLCPN6vwzIw";
        state_directory = "${config.users.users.${username}.home}/clawde/shorts-sketch";
        hours = [ 18 ];
      }
    ];
    after = [ "network-online.target" ];
    wants = [ "network-online.target" ];
    serviceConfig = {
      Type = "oneshot";
      ExecStart = notifier;
      StateDirectory = "shorts-publication-email";
      StateDirectoryMode = "0700";
      LoadCredential = "smtp-password:${config.age.secrets.jellyseerr-smtp-app-password.path}";
      UMask = "0077";
      TimeoutStartSec = "4min";
      MemoryMax = "128M";
      Nice = 10;
      NoNewPrivileges = true;
      PrivateTmp = true;
      ProtectSystem = "strict";
      ProtectHome = "read-only";
      CapabilityBoundingSet = [ "CAP_DAC_READ_SEARCH" ];
      RestrictAddressFamilies = [
        "AF_INET"
        "AF_INET6"
      ];
    };
  };
  systemd.timers.shorts-publication-email = {
    description = "Deliver newly published Shorts and retry unsent email";
    wantedBy = [ "timers.target" ];
    timerConfig = {
      OnBootSec = "2min";
      OnUnitInactiveSec = "5min";
      AccuracySec = "15s";
    };
  };
}
