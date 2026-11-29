{ config, lib, ... }:
let
  chiseTailnetBindAddress = import ../../../../media/tailnet-bind-address.nix { inherit lib; };
  stackWakeListenPort = 9447;
  arrStackCloudflareProxyApplications = [
    {
      hostname = "watch.lucaszanoni.com";
      coldStart = {
        displayName = "Jellyfin";
        readinessPath = "/health";
      };
      proxyPort = 9443;
      upstreamUrl = "http://127.0.0.1:8096";
      loginLocationRegexes = [ "^/Users/AuthenticateByName" ];
    }
    {
      hostname = "request.lucaszanoni.com";
      coldStart = {
        displayName = "Jellyseerr";
        readinessPath = "/api/v1/status";
      };
      proxyPort = 9444;
      upstreamUrl = "http://127.0.0.1:5055";
      loginLocationRegexes = [ "^/api/v1/auth/(jellyfin|plex|local)" ];
    }
    {
      hostname = "suwayomi.lucaszanoni.com";
      coldStart = {
        displayName = "Suwayomi";
        readinessPath = "/api/v1/settings/about";
      };
      proxyPort = 9452;
      upstreamUrl = "http://${chiseTailnetBindAddress}:4567";
      loginLocationRegexes = [ ];
    }
    {
      hostname = "readmeabook.lucaszanoni.com";
      coldStart = {
        displayName = "ReadMeABook";
        readinessPath = "/api/health";
      };
      proxyPort = 9454;
      upstreamUrl = "http://${chiseTailnetBindAddress}:3030";
      loginLocationRegexes = [ "^/api/auth/(local/login|admin/login|token/login|register)$" ];
    }
    {
      hostname = "audiobookshelf.lucaszanoni.com";
      coldStart = {
        displayName = "Audiobookshelf";
        readinessPath = "/ping";
      };
      proxyPort = 9455;
      upstreamUrl = "http://${chiseTailnetBindAddress}:13378";
      loginLocationRegexes = [ "^/login$" ];
    }
  ];
in
{
  custom = {
    cloudflareTunnelConnector.ingress = lib.mkAfter (
      map (application: {
        inherit (application) hostname;
        localServiceUrl = "http://127.0.0.1:${toString application.proxyPort}";
      }) arrStackCloudflareProxyApplications
      ++ [
        {
          hostname = "stream.lucaszanoni.com";
          localServiceUrl = "http://127.0.0.1:9446";
        }
      ]
    );

    cloudflareTunnelConnector.anyHostnamePathRoute = {
      pathRegex = "^${lib.escapeRegex config.custom.onDemandActivation.wakeEndpoint.path}$";
      localServiceUrl = "http://127.0.0.1:${toString stackWakeListenPort}";
    };

    onDemandActivation.wakeEndpoint = {
      enable = true;
      listenPort = stackWakeListenPort;
    };

    arrMediaLoginRateLimitProxy = {
      enable = true;
      origins = map (application: {
        listenPort = application.proxyPort;
        inherit (application) upstreamUrl loginLocationRegexes coldStart;
      }) arrStackCloudflareProxyApplications;
    };
  };
}
