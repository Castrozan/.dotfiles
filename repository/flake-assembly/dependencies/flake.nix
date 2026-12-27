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
      url = "github:Castrozan/agent-api/9df8d6e28b889e01de587fb66ed1237acc64570a";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    memory-system.url = "git+ssh://git@github.com/Castrozan/memory-system?rev=70a29f8f29e5a7be2ba77b010a721d0d0851db79";

    cockpit-session-bridge = {
      url = "github:Castrozan/cockpit-session-bridge/52936ce427ede179715f3e5ebcb2283d44672d59";
      flake = false;
    };

    quickshell-workspace-tools = {
      url = "github:Castrozan/quickshell-workspace-tools/83304727985fab09cb4b4a687e315a1b815275c8";
      flake = false;
    };

    workspace-window-switcher = {
      url = "github:Castrozan/workspace-window-switcher/fa3313b55b70d54318635b931a1dc61c77ccf0aa";
      flake = false;
    };

    karabiner-recovery = {
      url = "github:Castrozan/karabiner-recovery/2653c550184e598b5cf0dc505ccc54a81d4d121d";
      flake = false;
    };

    home-assistant.url = "github:Castrozan/home-assistant/7368715aef50255ef93bbabe6e79b8621e6f597c";
    home-assistant.inputs.nixpkgs.follows = "nixpkgs";

    clawde.url = "github:Castrozan/clawde/f777c00dd1929290d64d13d1a90b70904b245371";
    clawde.inputs.nixpkgs.follows = "nixpkgs";

    avatar = {
      url = "github:Castrozan/avatar/d61773a0c7c31b17c55cd3d3a16aaae9d020e08f";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        home-manager.follows = "home-manager";
        nix-darwin.follows = "nix-darwin";
      };
    };

    avatar-release-x86_64-linux = {
      url = "https://github.com/Castrozan/avatar/releases/download/build-d61773a0c7c31b17c55cd3d3a16aaae9d020e08f/avatar-x86_64-unknown-linux-gnu.tar.gz";
      flake = false;
    };

    avatar-release-aarch64-darwin = {
      url = "https://github.com/Castrozan/avatar/releases/download/build-d61773a0c7c31b17c55cd3d3a16aaae9d020e08f/avatar-aarch64-apple-darwin.tar.gz";
      flake = false;
    };

    agent-evals.url = "github:Castrozan/agent-evals/a261c5ff642de78923defcd28937c1bb2e914351";
    agent-evals.inputs.nixpkgs.follows = "nixpkgs";

    blood-nix.url = "github:grisetio/blood-nix/999e0a1abf1d38da02fd526a6f5d6033cc507404";
    blood-nix.inputs.nixpkgs.follows = "nixpkgs-unstable";

    sap = {
      url = "github:Castrozan/sap/1776857af78d2e162b51f81c7a0723f3dfec6c97";
      flake = false;
    };

    devenv.url = "github:cachix/devenv/v2.2.1";
    hyprland.url = "github:hyprwm/Hyprland/v0.55.2";
    herdr.url = "github:herdrdev/herdr/2ecf19a92fc3a7fff75b6ce3655ef04f4625ec01";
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
      url = "github:Castrozan/usage-reporting/5beb8ea582737ade306cc2c6af4856d74293b34b";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };
}
