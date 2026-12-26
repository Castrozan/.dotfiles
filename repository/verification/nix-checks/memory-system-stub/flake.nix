{
  description = "Public CI interface for the private memory-system input";
  inputs.nixpkgs.url = "github:nixos/nixpkgs/nixos-26.05";

  outputs = _: {
    homeManagerModules.default =
      { lib, ... }:
      {
        options.programs.memory-system = lib.mkOption {
          type = lib.types.attrsOf lib.types.anything;
          default = { };
        };
      };
  };
}
