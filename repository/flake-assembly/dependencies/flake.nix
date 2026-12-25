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

    commit-provenance = {
      url = "git+ssh://git@github.com/Castrozan/commit-provenance?rev=0d7a6e0d35b922571597cbaa9d9b718ae040f3cb";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.home-manager.follows = "home-manager";
    };

    hammerspoon = {
      url = "git+ssh://git@github.com/Castrozan/hammerspoon-config?ref=main&rev=4dad3e5f39289a0c1e8372ce2cbde15ecc7a35be";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.home-manager.follows = "home-manager";
    };

    agent-api = {
      url = "github:Castrozan/agent-api/52ebae0ea48b94526e3580b4962b0b466a7aa938";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    memory-system.url = "git+ssh://git@github.com/Castrozan/memory-system?rev=1b6c9a3ab7ad2effcd96a90cd5826f10cc5f53de";

    shorts-automation = {
      url = "github:Castrozan/shorts-automation/8d5e6a8cb36a083586a91a60d41418fbd7cdce13";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    a2a-client = {
      url = "github:Castrozan/a2a/6459a6705c927b21848089cdedb0536eb1ad66df";
      flake = false;
    };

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

    opencli-jobs = {
      url = "github:Castrozan/opencli-jobs/2b110a38037c16e2fe861aa323e475771ff86fb4";
      flake = false;
    };

    chrome-devtools-toolkit = {
      url = "github:Castrozan/chrome-devtools-toolkit/689c15e677c57839e439c61726bfc4e0f7ee38be";
      flake = false;
    };

    karabiner-recovery = {
      url = "github:Castrozan/karabiner-recovery/2653c550184e598b5cf0dc505ccc54a81d4d121d";
      flake = false;
    };

    home-assistant.url = "github:Castrozan/home-assistant/4118267d43166a5b52d0836b72a9e93ab82cab5a";
    home-assistant.inputs.nixpkgs.follows = "nixpkgs";

    clawde.url = "github:Castrozan/clawde/f777c00dd1929290d64d13d1a90b70904b245371";
    clawde.inputs.nixpkgs.follows = "nixpkgs";

    avatar = {
      url = "github:Castrozan/avatar/829792fd86b2caeeab49c769a53113e69bc78e30";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        home-manager.follows = "home-manager";
        nix-darwin.follows = "nix-darwin";
      };
    };

    avatar-release-x86_64-linux = {
      url = "https://github.com/Castrozan/avatar/releases/download/build-829792fd86b2caeeab49c769a53113e69bc78e30/avatar-x86_64-unknown-linux-gnu.tar.gz";
      flake = false;
    };

    avatar-release-aarch64-darwin = {
      url = "https://github.com/Castrozan/avatar/releases/download/build-829792fd86b2caeeab49c769a53113e69bc78e30/avatar-aarch64-apple-darwin.tar.gz";
      flake = false;
    };

    agent-evals.url = "github:Castrozan/agent-evals/ba9c9b87d19f6b7b61ee8a169b0862c8c1cf3066";
    agent-evals.inputs.nixpkgs.follows = "nixpkgs";

    read-it-later = {
      url = "git+ssh://git@github.com/Castrozan/read-it-later?rev=0524d88c1ddcb4c7ab2503e28ab24690722c5567";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    neovim = {
      url = "git+ssh://git@github.com/Castrozan/neovim?rev=b8d74a3feed4fe8d905952df2fe4601b087997a1";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.home-manager.follows = "home-manager";
    };

    orchestrator.url = "github:Castrozan/orchestrator/";
    orchestrator.inputs.nixpkgs.follows = "nixpkgs";

    blood-nix.url = "github:grisetio/blood-nix/1bfef7b63ed3423d69366674909c7d7e302c8fd1";
    blood-nix.inputs.nixpkgs.follows = "nixpkgs-unstable";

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
      url = "github:anomalyco/hex/v3.8.1";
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
