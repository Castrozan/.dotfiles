{ pkgs }:
let
  gibibyte = 1024 * 1024 * 1024;
  minimumFreeBytes = (if pkgs.stdenv.hostPlatform.isDarwin then 150 else 50) * gibibyte;
  targetFreeBytes = minimumFreeBytes + 20 * gibibyte;
  keptGenerations = 5;
in
{
  daemonEmergencyMinimumFreeBytes = 10 * gibibyte;
  daemonEmergencyTargetFreeBytes = 20 * gibibyte;
  checkIntervalSeconds = 15 * 60;

  collectionCommand =
    { stateFile, homeRoot }:
    [
      "${pkgs.python312}/bin/python3"
      "${./scripts/free_space_garbage_collection.py}"
      "--minimum-free-bytes"
      (toString minimumFreeBytes)
      "--target-free-bytes"
      (toString targetFreeBytes)
      "--kept-generations"
      (toString keptGenerations)
      "--state-file"
      stateFile
      "--home-root"
      homeRoot
    ];
}
