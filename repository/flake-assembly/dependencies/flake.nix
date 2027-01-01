{
  outputs = _: { };

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-26.05";
    nixpkgs-unstable.url = "github:nixos/nixpkgs/nixos-unstable";
    nixpkgs-latest.url = "github:nixos/nixpkgs/nixos-unstable";
    home-manager.url = "github:nix-community/home-manager/release-26.05";
    home-manager.inputs.nixpkgs.follows = "nixpkgs";

    nix-darwin.url = "github:nix-darwin/nix-darwin/nix-darwin-26.05";
    nix-darwin.inputs.nixpkgs.follows = "nixpkgs";

    stylix.url = "github:danth/stylix/release-26.05";
    stylix.inputs.nixpkgs.follows = "nixpkgs";

    private-config = {
      url = "git+ssh://git@github.com/Castrozan/private-config";
      flake = false;
    };

    arr-stack = {
      url = "git+ssh://git@github.com/Castrozan/arr-stack";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.home-manager.follows = "home-manager";
    };

    agent-api = {
      url = "github:Castrozan/agent-api/9455d5dc1ef3b94143c2a529cde01a7ce4fbd7fd";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    memory-system.url = "git+ssh://git@github.com/Castrozan/memory-system?rev=b3db6879c358008f4596043befa67c65b98598ac";

    cockpit-session-bridge = {
      url = "github:Castrozan/cockpit-session-bridge/3ed1e6045a7184cccdf3062cb24466808f81a6f3";
      flake = false;
    };

    quickshell-workspace-tools = {
      url = "github:Castrozan/quickshell-workspace-tools/eca6da3eabf4bef20fca2baf48c5eb55fad8d19f";
      flake = false;
    };

    workspace-window-switcher = {
      url = "github:Castrozan/workspace-window-switcher/03ee255b167cfd86a4ceca2a98e8df2dcb437a61";
      flake = false;
    };

    karabiner-recovery = {
      url = "github:Castrozan/karabiner-recovery/0715f2c02a15d1cfaf0fe64a78ba06761a34aa3c";
      flake = false;
    };

    home-assistant.url = "github:Castrozan/home-assistant/df52c4b5700fa77ac6b89d01e0afb9b4f156c4b2";
    home-assistant.inputs.nixpkgs.follows = "nixpkgs";

    clawde.url = "github:Castrozan/clawde/0db1659e12cd6fc279f222af3843679f4d00a3c1";
    clawde.inputs.nixpkgs.follows = "nixpkgs";

    avatar = {
      url = "github:Castrozan/avatar/e2f9d82e800735eb8648f31ac6d615f1f23a93f2";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        home-manager.follows = "home-manager";
        nix-darwin.follows = "nix-darwin";
      };
    };

    blood-nix.url = "github:grisetio/blood-nix/099288efcd8903807f3d17ecc854bed8f050d4e5";
    blood-nix.inputs.nixpkgs.follows = "nixpkgs-unstable";

    standin.url = "github:Castrozan/standin/c812f64d0cfd7e4d1ca140a0b14d8a0804caecca";
    standin.inputs.nixpkgs.follows = "nixpkgs";

    fleet-kernel = {
      url = "github:Castrozan/fleet-kernel/8b7540d1f3b673d9a9f372c43ac15a6bfb97eaea";
      flake = false;
    };
    sap = {
      url = "github:Castrozan/sap/a085955d9a74f99cfcd12f0533ee74914a21380c";
      flake = false;
    };

    devenv.url = "github:cachix/devenv/v2.2.1";
    hyprland.url = "github:hyprwm/Hyprland/v0.55.2";
    rex.url = "https://pkgs.superlogical.com/rex/nix/preview.tar.gz";
    rex.inputs.nixpkgs.follows = "nixpkgs";

    lazygit.url = "github:Castrozan/lazygit";
    lazygit.inputs.nixpkgs.follows = "nixpkgs";
    impasto.url = "github:Castrozan/impasto/deb39a443eb51b7efdc1b85148d03afb60d8bcbc";
    impasto.inputs.nixpkgs.follows = "nixpkgs-unstable";

    deploy-rs.url = "github:serokell/deploy-rs/56ceacc7431bf090cfdb7ac397b95bc0c5d47f9a";
    deploy-rs.inputs.nixpkgs.follows = "nixpkgs";
    nixgl.url = "github:nix-community/nixGL";
    nixgl.inputs.nixpkgs.follows = "nixpkgs";
    agenix.url = "github:ryantm/agenix";
    agenix.inputs.nixpkgs.follows = "nixpkgs";

    hex = {
      url = "github:anomalyco/hex/v3.9.1";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.home-manager.follows = "home-manager";
    };

    google-workspace-cli.url = "github:googleworkspace/cli/a3768d0e82ad83cca2da97724e46bea4ff0e6dbd";

    usage-reporting = {
      url = "github:Castrozan/usage-reporting/1386cd7051610f5c8e6577e13e5093b30abfecb2";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };
}
