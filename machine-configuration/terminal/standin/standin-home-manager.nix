{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
let
  inherit (pkgs.stdenv.hostPlatform) system;

  standin = inputs.standin.packages.${system}.default;

  release = inputs.blood-nix.legacyPackages.${system}.blood_0_0_30;
  linuxOnlyProgram =
    package:
    pkgs.callPackage package { blood = inputs.blood-nix.legacyPackages.${system}.blood_0_0_30; };

  bloodToolsSource = pkgs.fetchFromGitHub {
    owner = "anomalyco";
    repo = "blood";
    rev = "95b1925da470dace6dda9c4b5aac0155562b7ffc";
    hash = "sha256-pN7b65RqarnGo+6WQMSMJwSu4vuEo0fmt46mXz8+bkA=";
  };

  bloodProgram =
    name: version:
    release.buildBloodPackage {
      pname = name;
      inherit version;
      src = bloodToolsSource;
      entry = "${name}.main";
      doCheck = false;
    };

  bgit = pkgs.callPackage ./bgit-package.nix {
    blood = release;
  };
  smear = pkgs.callPackage ./smear-package.nix {
    blood = release;
  };
in
{
  home.packages = [
    standin
    bgit
    smear
  ]
  ++ lib.mapAttrsToList bloodProgram {
    bdu = "0.1.4";
    bfd = "0.1.6";
    bgrep = "0.1.10";
    bjq = "0.1.3";
  }
  ++ lib.optionals (system == "x86_64-linux") (
    map linuxOnlyProgram [
      ./brep-package.nix
      ./burl-package.nix
    ]
  )
  ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
    pkgs.ffmpeg
    (pkgs.callPackage ./gsed-package.nix { })
  ];

  xdg.configFile."standin/config".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./config
  );

  programs.bash.bashrcExtra = ''
    [[ $PATH != "$HOME/.local/share/standin/bin:"* ]] && { shopt -q login_shell || [[ ":$PATH:" != *":$HOME/.local/share/standin/bin:"* ]]; } && export PATH="$HOME/.local/share/standin/bin:$PATH"
  '';

  home.activation.linkReplacedCommands = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
    run env PATH="${config.home.path}/bin:$PATH" ${standin}/bin/standin link || echo "standin could not link its commands, so the originals run" >&2
  '';
}
