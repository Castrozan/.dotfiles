{ config, inputs, ... }:
let
  settings = config.services.arrStack;
  inherit (settings) bindAddress;
in
{
  imports = [
    inputs.arr-stack.nixosModules.stremio
    ./stremio-public-origin.nix
  ];

  home-manager.users.${settings.user} = {
    imports = [ inputs.arr-stack.homeManagerModules.stremio ];
    services.stremioWeb = {
      inherit bindAddress;
      publicWebUrl = "https://stream.lucaszanoni.com";
      prowlarrConfigFile = "${settings.directory}/config/prowlarr/config.xml";
      torboxApiKeyFile = "${config.users.users.${settings.user}.home}/.secrets/torbox-api-key";
      torboxApiKeyEncryptedSource = "${../../../../../secrets/credentials/media/torbox-api-key.age}";
    };
  };

  custom.onDemandActivation.services = {
    stremio-streaming-server = {
      listenStreams = [ "${bindAddress}:11470" ];
      backendAddress = "127.0.0.1:21470";
      backendService = "stremio-streaming-server";
    };
    stremio-comet = {
      listenStreams = [ "${bindAddress}:43214" ];
      backendAddress = "127.0.0.1:43224";
      backendService = "stremio-comet";
    };
  };
}
