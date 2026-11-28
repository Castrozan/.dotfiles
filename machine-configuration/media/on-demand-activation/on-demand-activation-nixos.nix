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
  wakeEndpoint = config.custom.onDemandActivation.wakeEndpoint;
  wakeSubrequestLocation = serviceName: "/wake-on-demand/${serviceName}";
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

  options.custom.onDemandActivation.wakeEndpoint = {
    enable = lib.mkEnableOption "an HTTP endpoint that wakes every on-demand service in the background";
    listenPort = lib.mkOption {
      type = lib.types.port;
      description = "Loopback port of the wake endpoint that the tunnel connector forwards to.";
    };
    path = lib.mkOption {
      type = lib.types.str;
      default = "/stack/wake/";
      description = "Request path that wakes the services.";
    };
  };

  config = {
    services.nginx = lib.mkIf wakeEndpoint.enable {
      enable = true;
      appendHttpConfig = ''
        limit_req_zone $server_name zone=onDemandWake:1m rate=2r/s;
      '';
      virtualHosts.on-demand-wake = {
        listen = [
          {
            addr = "127.0.0.1";
            port = wakeEndpoint.listenPort;
            ssl = false;
          }
        ];
        locations = {
          "/".return = "404";
          "= ${wakeEndpoint.path}".extraConfig = ''
            if ($request_method != GET) { return 405; }
            limit_req zone=onDemandWake burst=5 nodelay;
            add_header Cache-Control "no-store" always;
            ${lib.concatMapStringsSep "\n" (serviceName: "mirror ${wakeSubrequestLocation serviceName};") (
              builtins.attrNames onDemandServices
            )}
            mirror_request_body off;
            empty_gif;
          '';
        }
        // lib.mapAttrs' (
          serviceName: onDemandService:
          lib.nameValuePair "= ${wakeSubrequestLocation serviceName}" {
            proxyPass = "http://${builtins.head onDemandService.listenStreams}/";
            extraConfig = ''
              internal;
              proxy_pass_request_body off;
              proxy_set_header Content-Length "";
              proxy_connect_timeout 60s;
              proxy_read_timeout 60s;
            '';
          }
        ) onDemandServices;
      };
    };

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
