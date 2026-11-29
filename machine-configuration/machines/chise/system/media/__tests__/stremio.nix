{
  helpers,
  lib,
  self,
  ...
}:
let
  inherit (helpers) mkEvalCheck;
  configuration = self.nixosConfigurations.chise.config;
  settings = configuration.services.arrStack;
  inherit (settings) bindAddress;
  webSettings = configuration.home-manager.users.${settings.user}.services.stremioWeb;
  sockets = configuration.custom.onDemandActivation.services;
  publicOriginModule = import ../stremio-public-origin.nix { inherit lib; };
  publicOriginNginx = publicOriginModule.services.nginx;
  publicOriginVirtualHost = publicOriginNginx.virtualHosts.stremio-public-origin;
  publicOriginHttpConfig = publicOriginNginx.appendHttpConfig.content;
  mediaContainerSlice = self.nixosConfigurations.chise.config.systemd.slices.media-containers;
in
{
  chise-media-container-slice-preserves-rebuild-headroom =
    mkEvalCheck "chise-media-container-slice-preserves-rebuild-headroom"
      (
        mediaContainerSlice.sliceConfig.MemoryHigh == "3G"
        && mediaContainerSlice.sliceConfig.MemoryMax == "5G"
        && mediaContainerSlice.sliceConfig.MemorySwapMax == "3G"
      )
      "the shared media-container slice must reclaim above 3 GiB and enforce 5 GiB RAM plus 3 GiB swap ceilings, preserving enough machine headroom for a measured Nix evaluator without forcing ordinary media traffic into an early OOM";

  chise-stremio-host-configuration =
    mkEvalCheck "chise-stremio-host-configuration"
      (
        webSettings.bindAddress == bindAddress
        && webSettings.publicWebUrl == "https://stream.lucaszanoni.com"
        && webSettings.prowlarrConfigFile == "${settings.directory}/config/prowlarr/config.xml"
        &&
          webSettings.torboxApiKeyFile
          == "${configuration.users.users.${settings.user}.home}/.secrets/torbox-api-key"
        && lib.hasSuffix "-torbox-api-key.age" webSettings.torboxApiKeyEncryptedSource
        && sockets.stremio-streaming-server.listenStreams == [ "${bindAddress}:11470" ]
        && sockets.stremio-streaming-server.backendAddress == "127.0.0.1:21470"
        && sockets.stremio-streaming-server.backendService == "stremio-streaming-server"
        && sockets.stremio-comet.listenStreams == [ "${bindAddress}:43214" ]
        && sockets.stremio-comet.backendAddress == "127.0.0.1:43224"
        && sockets.stremio-comet.backendService == "stremio-comet"
      )
      "Chise must pass the existing credentials and private on-demand endpoints to Arr's Stremio modules";

  chise-stremio-public-origin-is-loopback-only =
    mkEvalCheck "chise-stremio-public-origin-is-loopback-only"
      (
        publicOriginVirtualHost.listen == [
          {
            addr = "127.0.0.1";
            port = 9446;
            ssl = false;
          }
        ]
        && publicOriginVirtualHost.locations."/".proxyPass == "http://${bindAddress}:43212"
        && publicOriginVirtualHost.locations."/server/".proxyPass == "http://${bindAddress}:11470/"
        && publicOriginVirtualHost.locations."/comet/".proxyPass == "http://${bindAddress}:43212/comet/"
      )
      "the public Stremio origin must expose one loopback listener to cloudflared and keep every upstream service on the tailnet";

  chise-stremio-public-origin-rewrites-hls-media-url =
    mkEvalCheck "chise-stremio-public-origin-rewrites-hls-media-url"
      (
        lib.hasInfix "stream[.]lucaszanoni[.]com%2fserver" publicOriginHttpConfig
        && lib.hasInfix "127.0.0.1%3A11470" publicOriginHttpConfig
        && publicOriginVirtualHost.locations."/hlsv2/".proxyPass == "http://${bindAddress}:11470"
        &&
          lib.hasInfix "set $args $stremioInternalHlsArguments;"
            publicOriginVirtualHost.locations."/hlsv2/".extraConfig
      )
      "the public Stremio HLS proxy must replace its recursive public media URL with the streaming server's own loopback URL before probing and segmenting";
}
