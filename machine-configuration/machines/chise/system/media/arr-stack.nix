{
  config,
  inputs,
  lib,
  ...
}:
let
  bindAddress = import ../../../../media/tailnet-bind-address.nix { inherit lib; };
  secret = name: {
    file = config.age.secrets.${name}.path;
    source = config.age.secrets.${name}.file;
  };
  onDemandFrontEnds = {
    suwayomi = {
      composeServices = [
        "flaresolverr"
        "suwayomi"
      ];
      publicPort = 4567;
      backendPort = 24567;
    };
    jellyfin = {
      composeServices = [ "jellyfin" ];
      publicPort = 8096;
      backendPort = 28096;
    };
    jellyseerr = {
      composeServices = [ "jellyseerr" ];
      publicPort = 5055;
      backendPort = 25055;
    };
    readmeabook = {
      composeServices = [ "readmeabook" ];
      publicPort = 3030;
      backendPort = 23030;
    };
    audiobookshelf = {
      composeServices = [ "audiobookshelf" ];
      publicPort = 13378;
      backendPort = 23378;
    };
  };
  loopbackReachableFrontEnds = [
    "jellyfin"
    "jellyseerr"
  ];
in
{
  imports = [
    inputs.arr-stack.nixosModules.default
    ./arr-stack-origins.nix
  ];

  services.arrStack = {
    enable = true;
    user = "zanoni";
    userId = 1000;
    groupId = 100;
    directory = "/home/zanoni/arr-stack";
    inherit bindAddress;
    loginUsername = "lucas";
    hardwareAcceleration = "nvidia";
    keepChainAlwaysOn = false;
    containerCgroupParent = "media-containers.slice";
    dataDeviceUnit = "dev-disk-by\\x2dlabel-arr\\x2ddata.device";
    dataMountUnit = "home-zanoni-arr\\x2dstack-data.mount";
    publicRequesterUsername = "lucas";
    jellyfinPublicUrl = "https://watch.lucaszanoni.com";
    readmeabookPublicUrl = "https://readmeabook.lucaszanoni.com";
    accounts = {
      privateLibraryAccounts = [
        "private-requests"
        "jellyseerr"
      ];
      administratorAccounts = [ "jellyseerr" ];
      advancedRequestAccounts = [
        "lucas"
        "rogerio"
      ];
    };
    smtp = {
      username = "castro.lucas290@gmail.com";
      sender = "castro.lucas290@gmail.com";
      recipient = "castro.lucas290@gmail.com";
    };
    secrets = {
      jellyfinApiKey = secret "jellyfin-admin-api-key";
      qbittorrentPassword = secret "arr-qbittorrent-password";
      radarrPassword = secret "arr-radarr-password";
      sonarrPassword = secret "arr-sonarr-password";
      prowlarrPassword = secret "arr-prowlarr-password";
      bazarrPassword = secret "arr-bazarr-password";
      samaritanoApiKey = secret "arr-samaritano-indexer-apikey";
      smtpPassword = secret "jellyseerr-smtp-app-password";
      extensionRepositories = secret "suwayomi-extension-repositories";
      audiobookshelfPassword = secret "arr-audiobookshelf-password";
      readmeabookPassword = secret "arr-readmeabook-password";
    };
    onDemandFrontEnds = lib.mapAttrs (_: frontEnd: {
      inherit (frontEnd) composeServices backendPort;
    }) onDemandFrontEnds;
  };

  systemd.services = lib.mapAttrs' (
    name: _:
    lib.nameValuePair "arr-stack-on-demand-${name}" {
      requires = lib.mkForce [ "docker.service" ];
      wants = [ "home-manager-zanoni.service" ];
    }
  ) onDemandFrontEnds;

  custom.arrStackOnDemandSupervisor.enable = lib.mkForce false;

  networking.hosts = lib.optionalAttrs (bindAddress != "127.0.0.1") {
    "${bindAddress}" = [ "arr" ];
  };

  custom.onDemandActivation.services = lib.mapAttrs (name: frontEnd: {
    listenStreams = lib.unique (
      [ "${bindAddress}:${toString frontEnd.publicPort}" ]
      ++ lib.optional (lib.elem name loopbackReachableFrontEnds) "127.0.0.1:${toString frontEnd.publicPort}"
    );
    backendAddress = "127.0.0.1:${toString frontEnd.backendPort}";
    backendService = "arr-stack-on-demand-${name}";
  }) onDemandFrontEnds;
}
