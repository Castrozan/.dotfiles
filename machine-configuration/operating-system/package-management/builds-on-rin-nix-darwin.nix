{ lib, username, ... }:
let
  machineRegistryPath = ../../../private-configuration/machines.nix;
  builderAlias = "rin-nix-builder";
  identityFile = "/Users/${username}/.ssh/id_ed25519";
in
lib.mkIf (builtins.pathExists machineRegistryPath) {
  programs.ssh = {
    extraConfig = ''
      Host ${builderAlias}
        HostName ${(import machineRegistryPath).rin.tailscaleIp}
        HostKeyAlias ${builderAlias}
        User ${username}
        IdentityFile ${identityFile}
        IdentitiesOnly yes
        ConnectTimeout 5
        ServerAliveInterval 15
    '';
    knownHosts.${builderAlias}.publicKey =
      "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINOxdbPmuHnX5ZpB1asR0TgUOb9QrDmULFv9/uOliJcQ";
  };

  environment.etc."nix/rin-public-source".text = ''
    ssh-ng://${username}@${builderAlias} aarch64-darwin ${identityFile} 4 1 big-parallel
  '';

  nix = {
    distributedBuilds = true;
    buildMachines = [
      {
        hostName = builderAlias;
        protocol = "ssh-ng";
        systems = [ "aarch64-darwin" ];
        sshUser = username;
        sshKey = identityFile;
        maxJobs = 4;
        supportedFeatures = [ "big-parallel" ];
        mandatoryFeatures = [ "big-parallel" ];
      }
    ];
    settings.builders-use-substitutes = true;
  };
}
