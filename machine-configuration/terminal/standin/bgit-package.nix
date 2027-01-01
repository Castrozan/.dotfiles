{
  blood,
  fetchFromGitHub,
  lib,
  stdenv,
}:
(blood.buildBloodPackage {
  pname = "bgit";
  version = "0.5.0";
  src = fetchFromGitHub {
    owner = "anomalyco";
    repo = "blood-git";
    rev = "42a6b3f00fcd56956101d92eeda978d29449ef6e";
    hash = "sha256-YwtMI5qPSdpQsGxcuGhAgn2+yYkyH4sxZmeMNDgmkbc=";
  };
  lockFile = ./bgit-package.lock;
  entry = "bgit_cli.main";
  doCheck = false;
}).overrideAttrs
  (
    lib.optionalAttrs stdenv.hostPlatform.isx86_64 {
      BLOOD_CPU = "x86-64-v3";
    }
  )
