{
  helpers,
  lib,
  self,
  ...
}:
let
  inherit (helpers) mkEvalCheck;
  tailnetBindAddress = import ../../tailnet-bind-address.nix { inherit lib; };
  chiseConfiguration = self.nixosConfigurations.chise.config;
  chiseSystemd = chiseConfiguration.systemd;
  onDemandServices = chiseConfiguration.custom.onDemandActivation.services;
  onDemandServiceNames = builtins.attrNames onDemandServices;
  everyOnDemandService =
    predicate: builtins.all (name: predicate name onDemandServices.${name}) onDemandServiceNames;
  socketMatches =
    name: service:
    let
      socket = chiseSystemd.sockets.${name};
    in
    socket.socketConfig.ListenStream == service.listenStreams
    && socket.socketConfig.FreeBind
    && socket.socketConfig.Service == "${name}-proxy.service"
    && socket.wantedBy == [ "sockets.target" ];
  proxyMatches =
    name: service:
    let
      proxy = chiseSystemd.services."${name}-proxy";
    in
    proxy.serviceConfig.Type == "notify"
    && lib.hasInfix "systemd-socket-proxyd" proxy.serviceConfig.ExecStart
    && lib.hasSuffix " --exit-idle-time=${toString service.idleExitSeconds}s ${service.backendAddress}" proxy.serviceConfig.ExecStart
    && proxy.serviceConfig.TimeoutStartSec == service.startTimeoutSeconds
    && builtins.elem "${service.backendService}.service" proxy.requires
    && builtins.elem "${name}.socket" proxy.requires
    && proxy.wantedBy == [ ];
  backendMatches =
    _name: service:
    let
      backend = chiseSystemd.services.${service.backendService};
    in
    backend.unitConfig.StopWhenUnneeded == true && backend.wantedBy == [ ];
  contractMatches =
    contract: name:
    builtins.hasAttr name onDemandServices
    && onDemandServices.${name}.listenStreams == contract.listenStreams
    && onDemandServices.${name}.backendAddress == contract.backendAddress
    && onDemandServices.${name}.backendService == contract.backendService;
  stremioAndSuwayomiContracts = {
    stremio-comet = {
      listenStreams = [ "${tailnetBindAddress}:43214" ];
      backendAddress = "127.0.0.1:43224";
      backendService = "stremio-comet";
    };
    stremio-streaming-server = {
      listenStreams = [ "${tailnetBindAddress}:11470" ];
      backendAddress = "127.0.0.1:21470";
      backendService = "stremio-streaming-server";
    };
    suwayomi = {
      listenStreams = [ "${tailnetBindAddress}:4567" ];
      backendAddress = "127.0.0.1:24567";
      backendService = "arr-stack-on-demand-suwayomi";
    };
  };
  wakeEndpoint = chiseConfiguration.custom.onDemandActivation.wakeEndpoint;
  wakeVirtualHost = chiseConfiguration.services.nginx.virtualHosts.on-demand-wake;
  wakeEntryLocation = wakeVirtualHost.locations."= ${wakeEndpoint.path}";
  wakeSubrequestMirrorsEveryService = builtins.all (
    name:
    let
      subrequest = wakeVirtualHost.locations."= /wake-on-demand/${name}";
    in
    lib.hasInfix "mirror /wake-on-demand/${name};" wakeEntryLocation.extraConfig
    && subrequest.proxyPass == "http://${builtins.head onDemandServices.${name}.listenStreams}/"
    && lib.hasInfix "internal;" subrequest.extraConfig
    && lib.hasInfix "proxy_pass_request_body off;" subrequest.extraConfig
  ) onDemandServiceNames;
  readinessGateMatches =
    healthUrl: unit:
    unit.serviceConfig.Type == "exec"
    && unit.serviceConfig.Restart == "on-failure"
    && unit.serviceConfig.TimeoutStartSec == "330s"
    && lib.hasSuffix " ${healthUrl}" unit.serviceConfig.ExecStartPost;
in
{
  chise-on-demand-sockets-are-freebind-and-enabled-at-sockets-target =
    mkEvalCheck "chise-on-demand-sockets-are-freebind-and-enabled-at-sockets-target"
      (onDemandServiceNames != [ ] && everyOnDemandService socketMatches)
      "every on-demand service must have a FreeBind socket on its public addresses that hands connections to its proxy and is enabled at sockets.target";

  chise-on-demand-proxies-exit-when-idle-and-cover-backend-start =
    mkEvalCheck "chise-on-demand-proxies-exit-when-idle-and-cover-backend-start"
      (everyOnDemandService proxyMatches)
      "every on-demand proxy must be a notify socket proxy to its loopback backend, exit after the configured idle time, bound its start to the backend start timeout, and require the backend and its socket";

  chise-on-demand-backends-stop-when-unneeded =
    mkEvalCheck "chise-on-demand-backends-stop-when-unneeded" (everyOnDemandService backendMatches)
      "every on-demand backend must carry StopWhenUnneeded and must not be wanted by any target, so the proxy's idle exit stops the container";

  chise-on-demand-stremio-and-suwayomi-are-socket-activated-at-contract-addresses =
    mkEvalCheck "chise-on-demand-stremio-and-suwayomi-are-socket-activated-at-contract-addresses"
      (builtins.all (name: contractMatches stremioAndSuwayomiContracts.${name} name) (
        builtins.attrNames stremioAndSuwayomiContracts
      ))
      "Stremio Comet, the Stremio streaming server and Suwayomi must each be socket-activated on their public tailnet port with their loopback backend behind the proxy";

  chise-on-demand-stremio-backends-report-ready-only-after-health =
    mkEvalCheck "chise-on-demand-stremio-backends-report-ready-only-after-health"
      (
        readinessGateMatches "http://127.0.0.1:43224/health" chiseSystemd.services.stremio-comet
        && readinessGateMatches "http://127.0.0.1:21470/" chiseSystemd.services.stremio-streaming-server
      )
      "the Stremio backends must start on demand and report started only after their loopback health endpoint answers, so the socket proxy never forwards to a half-started server";

  chise-on-demand-wake-endpoint-mirrors-every-service-from-loopback-only =
    mkEvalCheck "chise-on-demand-wake-endpoint-mirrors-every-service-from-loopback-only"
      (
        wakeEndpoint.enable
        && wakeEndpoint.path == "/stack/wake/"
        && builtins.length wakeVirtualHost.listen == 1
        && builtins.all (
          listener: listener.addr == "127.0.0.1" && listener.port == wakeEndpoint.listenPort && !listener.ssl
        ) wakeVirtualHost.listen
        && wakeVirtualHost.locations."/".return == "404"
        && wakeSubrequestMirrorsEveryService
        && lib.hasInfix "if ($request_method != GET) { return 405; }" wakeEntryLocation.extraConfig
        && lib.hasInfix "limit_req zone=onDemandWake" wakeEntryLocation.extraConfig
        && lib.hasInfix "empty_gif;" wakeEntryLocation.extraConfig
      )
      "the wake endpoint must listen on loopback only, answer GET with an immediate empty response, rate limit, and mirror one body-less request to the public socket of every on-demand service";

  chise-on-demand-wake-endpoint-is-reachable-through-the-tunnel =
    mkEvalCheck "chise-on-demand-wake-endpoint-is-reachable-through-the-tunnel"
      (
        chiseConfiguration.custom.cloudflareTunnelConnector.anyHostnamePathRoute == {
          pathRegex = "^/stack/wake/$";
          localServiceUrl = "http://127.0.0.1:${toString wakeEndpoint.listenPort}";
        }
      )
      "the tunnel connector must forward exactly the wake path to the loopback wake endpoint on its existing hostnames, so the wake needs no hostname of its own";
}
