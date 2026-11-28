{
  config,
  lib,
  pkgs,
  ...
}:
let
  onDemandServices = config.custom.onDemandActivation.services;
  proxyUnitName = serviceName: "${serviceName}-proxy";
  socketProxyBinary = "${pkgs.systemd}/lib/systemd/systemd-socket-proxyd";
in
{
  options.custom.onDemandActivation.services = lib.mkOption {
    default = { };
    description = "Services that run only while a client connects to their public socket.";
    type = lib.types.attrsOf (
      lib.types.submodule {
        options = {
          listenStreams = lib.mkOption {
            type = lib.types.listOf lib.types.str;
            description = "Public addresses whose connections start the backend.";
          };
          backendAddress = lib.mkOption {
            type = lib.types.str;
            description = "Address the proxy forwards connections to once the backend is ready.";
          };
          backendService = lib.mkOption {
            type = lib.types.str;
            description = "Backend unit name without the .service suffix; systemd stops it when the proxy goes idle.";
          };
          idleExitSeconds = lib.mkOption {
            type = lib.types.int;
            default = 900;
            description = "Seconds without connections after which the proxy exits and the backend stops.";
          };
          startTimeoutSeconds = lib.mkOption {
            type = lib.types.int;
            default = 330;
            description = "Seconds allowed for the backend to become ready during a connection-triggered start.";
          };
        };
      }
    );
  };

  config = {
    systemd.sockets = lib.mapAttrs (serviceName: onDemandService: {
      description = "On-demand listener for ${serviceName}";
      wantedBy = [ "sockets.target" ];
      socketConfig = {
        ListenStream = onDemandService.listenStreams;
        FreeBind = true;
        Service = "${proxyUnitName serviceName}.service";
      };
    }) onDemandServices;

    systemd.services = lib.concatMapAttrs (serviceName: onDemandService: {
      ${proxyUnitName serviceName} = {
        description = "On-demand proxy for ${serviceName}";
        requires = [
          "${onDemandService.backendService}.service"
          "${serviceName}.socket"
        ];
        after = [
          "${onDemandService.backendService}.service"
          "${serviceName}.socket"
        ];
        serviceConfig = {
          Type = "notify";
          Sockets = [ "${serviceName}.socket" ];
          ExecStart = "${socketProxyBinary} --exit-idle-time=${toString onDemandService.idleExitSeconds}s ${onDemandService.backendAddress}";
          TimeoutStartSec = onDemandService.startTimeoutSeconds;
          NoNewPrivileges = true;
        };
      };
      ${onDemandService.backendService}.unitConfig.StopWhenUnneeded = true;
    }) onDemandServices;
  };
}
