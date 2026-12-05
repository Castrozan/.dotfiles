{ config, ... }:
{
  assertions = [
    {
      assertion = config.virtualisation.docker.enableOnBoot;
      message = "Docker must start on boot — containers created with --restart=always (Portainer, monitoring stacks) require the daemon running at boot to honor restart policies";
    }
  ];

  virtualisation.docker = {
    enable = true;
    enableOnBoot = true;
  };
  users.extraGroups.docker.members = [ "zanoni" ];
}
