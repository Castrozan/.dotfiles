{
  description = "Public CI interface for the private memory-system input";
  inputs.nixpkgs.url = "github:nixos/nixpkgs/nixos-26.05";

  outputs = _: {
    skill = ./skill;
    homeManagerModules.default = { };
  };
}
