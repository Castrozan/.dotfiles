{ pkgs, inputs }:
import (inputs.a2a-client + "/a2a-client-package.nix") {
  inherit pkgs;
  identityPythonPaths = [
    ../../servants
    ../../hooks/runtime/common
  ];
}
