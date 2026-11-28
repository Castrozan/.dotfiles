{
  helpers,
  pkgs,
  lib,
  ...
}:
let
  inherit (helpers) mkEvalCheck;

  evalCloudflareTunnelConnector =
    connectorSettings:
    (lib.evalModules {
      modules = [
        ../../../../network/cloudflare-tunnel-connector/cloudflare-tunnel-connector-nixos.nix
        {
          options.services.cloudflared = lib.mkOption {
            type = lib.types.attrs;
            default = { };
          };
          config._module.args.pkgs = pkgs;
          config.custom.cloudflareTunnelConnector = connectorSettings;
        }
      ];
    }).config;

  cloudflareTunnelConnectorTunnelId = "00000000-0000-0000-0000-000000000000";

  cloudflareTunnelConnectorDisabled = evalCloudflareTunnelConnector {
    enable = false;
  };

  cloudflareTunnelConnectorEnabled = evalCloudflareTunnelConnector {
    enable = true;
    tunnelId = cloudflareTunnelConnectorTunnelId;
    ingress = [
      {
        hostname = "chise-session-origin.lucaszanoni.com";
        localServiceUrl = "http://127.0.0.1:8787";
      }
      {
        hostname = "watch.lucaszanoni.com";
        localServiceUrl = "http://127.0.0.1:9443";
      }
      {
        hostname = "request.lucaszanoni.com";
        localServiceUrl = "http://127.0.0.1:9444";
      }
      {
        hostname = "stream.lucaszanoni.com";
        localServiceUrl = "http://127.0.0.1:9446";
      }
    ];
    credentialsFile = "/run/agenix/chise-session-connector-credentials";
  };

  cloudflareTunnelConnectorEnabledTunnel =
    cloudflareTunnelConnectorEnabled.services.cloudflared.tunnels.${cloudflareTunnelConnectorTunnelId};

  cloudflareTunnelConnectorWithPathRouteTunnel =
    (evalCloudflareTunnelConnector {
      enable = true;
      tunnelId = cloudflareTunnelConnectorTunnelId;
      ingress = [
        {
          hostname = "chise-session-origin.lucaszanoni.com";
          localServiceUrl = "http://127.0.0.1:8787";
        }
      ];
      anyHostnamePathRoute = {
        pathRegex = "^/stack/wake/$";
        localServiceUrl = "http://127.0.0.1:9447";
      };
    }).services.cloudflared.tunnels.${cloudflareTunnelConnectorTunnelId};
in
{
  chise-cloudflare-tunnel-connector-path-route-matches-every-hostname-beside-the-hostname-routes =
    mkEvalCheck
      "chise-cloudflare-tunnel-connector-path-route-matches-every-hostname-beside-the-hostname-routes"
      (
        cloudflareTunnelConnectorWithPathRouteTunnel.ingress."*" == {
          path = "^/stack/wake/$";
          service = "http://127.0.0.1:9447";
        }
        &&
          cloudflareTunnelConnectorWithPathRouteTunnel.ingress."chise-session-origin.lucaszanoni.com"
          == "http://127.0.0.1:8787"
        && !(cloudflareTunnelConnectorEnabledTunnel.ingress ? "*")
      )
      "a declared path route must become one any-hostname path rule that leaves every hostname route intact, and no such rule may exist when none is declared";

  chise-cloudflare-tunnel-connector-disabled-publishes-nothing =
    mkEvalCheck "chise-cloudflare-tunnel-connector-disabled-publishes-nothing"
      (!(cloudflareTunnelConnectorDisabled.services.cloudflared.enable or false))
      "the Cloudflare Tunnel connector must publish no cloudflared service while disabled, so a host that does not opt in exposes no public origin and the cockpit session bridge stays reachable only over loopback";

  chise-cloudflare-tunnel-connector-enabled-turns-on-cloudflared =
    mkEvalCheck "chise-cloudflare-tunnel-connector-enabled-turns-on-cloudflared"
      cloudflareTunnelConnectorEnabled.services.cloudflared.enable
      "an enabled Cloudflare Tunnel connector must turn cloudflared on so the owner-only cockpit terminal reaches the cockpit session bridge over the named tunnel";

  chise-cloudflare-tunnel-connector-runs-emudhra-distrusting-cloudflared =
    mkEvalCheck "chise-cloudflare-tunnel-connector-runs-emudhra-distrusting-cloudflared"
      (lib.versionAtLeast cloudflareTunnelConnectorEnabled.services.cloudflared.package.version "2026.10.2")
      "an enabled connector must run cloudflared 2026.10.2 or later, which distrusts the compromised eMudhra intermediates, rather than the older nixpkgs build that still trusts them";

  chise-cloudflare-tunnel-connector-registers-tunnel-by-id =
    mkEvalCheck "chise-cloudflare-tunnel-connector-registers-tunnel-by-id"
      (builtins.hasAttr cloudflareTunnelConnectorTunnelId cloudflareTunnelConnectorEnabled.services.cloudflared.tunnels)
      "the connector must register the named tunnel under its configured tunnelId so cloudflared runs the provisioned tunnel rather than an empty default";

  chise-cloudflare-tunnel-connector-ingress-routes-declared-origins-to-loopback =
    mkEvalCheck "chise-cloudflare-tunnel-connector-ingress-routes-declared-origins-to-loopback"
      (
        cloudflareTunnelConnectorEnabledTunnel.ingress."chise-session-origin.lucaszanoni.com"
        == "http://127.0.0.1:8787"
        && cloudflareTunnelConnectorEnabledTunnel.ingress."watch.lucaszanoni.com" == "http://127.0.0.1:9443"
        &&
          cloudflareTunnelConnectorEnabledTunnel.ingress."request.lucaszanoni.com" == "http://127.0.0.1:9444"
        &&
          cloudflareTunnelConnectorEnabledTunnel.ingress."stream.lucaszanoni.com" == "http://127.0.0.1:9446"
      )
      "the connector must route each declared session and private media origin hostname to its loopback service so it exposes no undeclared host service";

  chise-cloudflare-tunnel-connector-credentials-from-agenix =
    mkEvalCheck "chise-cloudflare-tunnel-connector-credentials-from-agenix"
      (
        cloudflareTunnelConnectorEnabledTunnel.credentialsFile
        == "/run/agenix/chise-session-connector-credentials"
      )
      "the connector must take its tunnel credentials from the agenix-provisioned path so the account tag and tunnel secret never enter the Nix store";
}
