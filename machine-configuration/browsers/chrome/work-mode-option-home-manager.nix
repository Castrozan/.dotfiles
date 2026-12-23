{ lib, ... }:
{
  options.custom.workMode.enable = lib.mkEnableOption "the work-mode switch that keeps the work browser closed until it is turned on";
}
