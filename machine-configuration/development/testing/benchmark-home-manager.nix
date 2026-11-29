{
  pkgs,
  lib,
  hostname,
  ...
}:
let
  mkTestingPythonScript = import ./make-testing-python-script.nix {
    inherit pkgs hostname;
  };

  desktopBenchmarkIsHyprlandOnlyAndUnavailableOnDarwin =
    lib.optional pkgs.stdenv.hostPlatform.isLinux
      (mkTestingPythonScript {
        name = "benchmark-desktop";
        source = ../../../repository/verification/benchmarks/scripts/benchmark_desktop.py;
      });
in
{
  home.packages = [
    (mkTestingPythonScript {
      name = "benchmark-rebuild";
      source = ../../../repository/verification/benchmarks/scripts/benchmark_rebuild.py;
    })
    (mkTestingPythonScript {
      name = "benchmark-shell";
      source = ../../../repository/verification/benchmarks/scripts/benchmark_shell.py;
    })
  ]
  ++ desktopBenchmarkIsHyprlandOnlyAndUnavailableOnDarwin;
}
