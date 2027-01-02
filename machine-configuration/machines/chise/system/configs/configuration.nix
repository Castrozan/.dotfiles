{
  pkgs,
  lib,
  nixpkgs-version,
  ...
}:
{
  imports = [
    ./audio.nix
    ../../../../media/video-production/shorts-notifications-nixos.nix
    ../../../../media/avatar/avatar-virtual-camera-nixos.nix
    ./nvidia.nix
    ./libinput-quirks.nix
    ./keyboard-backlight.nix
    ./nix-daemon.nix
    ../../../../operating-system/storage-maintenance/nix-store/free-space-garbage-collection-nixos.nix
    ../../../../operating-system/storage-maintenance/temporary-directory/temporary-directory-cleanup-nixos.nix
    ./memory-pressure.nix
    ./cpu-thermal.nix
    ../scripts
    ../../../../desktop/xdg-portal/xdg-portal-nixos.nix
    ../../../../network/network-optimization/network-optimization-nixos.nix
    ../../../../devices/mice/corsair-mouse/corsair-mouse-nixos.nix
    ../../../../devices/keyboards/corne-keyboard/corne-keyboard-nixos.nix
  ];

  boot = {
    loader = {
      systemd-boot = {
        enable = true;
        configurationLimit = 5;
      };
      efi.canTouchEfiVariables = true;
    };
  };

  fileSystems = lib.mkForce {
    "/" = {
      device = "/dev/disk/by-uuid/328f423f-3f0b-4a00-a4a9-71a0f6b645ca";
      fsType = "ext4";
    };
    "/boot" = {
      device = "/dev/disk/by-label/NIXOS_BOOT";
      fsType = "vfat";
      options = [
        "fmask=0077"
        "dmask=0077"
      ];
    };
    "/home/zanoni/arr-stack/data" = {
      device = "/dev/disk/by-label/arr-data";
      fsType = "ext4";
      options = [
        "nofail"
        "x-systemd.device-timeout=10s"
      ];
    };
  };

  hardware.block.scheduler.nvme0n1 = "mq-deadline";

  nixpkgs.config.allowUnfree = true;

  documentation = {
    man.cache.enable = false;
    doc.enable = false;
    nixos.enable = false;
  };

  system.stateVersion = nixpkgs-version;

  networking = {
    hostName = "nixos";
    networkmanager.enable = true;
    modemmanager.enable = false;
  };

  time.timeZone = "America/Sao_Paulo";

  i18n = {
    defaultLocale = "en_US.UTF-8";
    extraLocaleSettings = {
      LC_ADDRESS = "pt_BR.UTF-8";
      LC_IDENTIFICATION = "pt_BR.UTF-8";
      LC_MEASUREMENT = "pt_BR.UTF-8";
      LC_MONETARY = "pt_BR.UTF-8";
      LC_NAME = "pt_BR.UTF-8";
      LC_NUMERIC = "pt_BR.UTF-8";
      LC_PAPER = "pt_BR.UTF-8";
      LC_TELEPHONE = "pt_BR.UTF-8";
      LC_TIME = "pt_BR.UTF-8";
    };
  };

  programs = {
    dconf.enable = true;
    command-not-found.enable = false;
    nano.enable = false;
    ssh.enableAskPassword = false;
  };

  console.keyMap = "br-abnt2";

  custom.xdgPortal.enable = true;

  services = {
    xserver = {
      enable = true;
      excludePackages = [ pkgs.xterm ];
      xkb = {
        layout = "br";
        variant = "nodeadkeys";
      };
    };
    gnome.gnome-keyring.enable = true;
    upower.enable = true;

    libinput = {
      enable = true;
      touchpad = {
        accelSpeed = "0.6";
        accelProfile = "adaptive";
        naturalScrolling = false;
        tapping = true;
        clickMethod = "clickfinger";
        disableWhileTyping = true;
        additionalOptions = ''
          Option "PalmDetection" "1"
          Option "TappingDragLock" "1"
          Option "Sensitivity" "0.8"
        '';
      };
    };

    udev.extraRules = builtins.readFile ./udev-rules/99-dell-g15-touchpad.rules;
  };

  environment.systemPackages = with pkgs; [
    lm_sensors
    mesa-demos
    vulkan-tools
    pciutils
    usbutils
    ffmpeg-full
  ];
}
