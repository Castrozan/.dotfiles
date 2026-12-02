{ pkgs }:
let
  inherit (pkgs) lib stdenv fetchurl;
  version = "0.1.23";
  sources = {
    x86_64-linux = {
      url = "https://releases.herdr.dev/core/${version}/herdr-core-linux-x86_64.tar.gz";
      hash = "sha256-wneaGD2NrlGD4Io0krf8sk6V1domOGQoNlqISpwCBm0=";
    };
    aarch64-linux = {
      url = "https://releases.herdr.dev/core/${version}/herdr-core-linux-aarch64.tar.gz";
      hash = "sha256-fqLUo+0dW4uTMx9yZmqr9uIZ3HPBeRqEq0/0pu+TSD0=";
    };
    aarch64-darwin = {
      url = "https://releases.herdr.dev/core/${version}/herdr-core-macos-aarch64.tar.gz";
      hash = "sha256-QmJ8uTKNGBuAqqgvZOT0BP198S+fjHIyadcgjV6nbQk=";
    };
    x86_64-darwin = {
      url = "https://releases.herdr.dev/core/${version}/herdr-core-macos-x86_64.tar.gz";
      hash = "sha256-4PtWoe1iCb//CCrXg0TitYR/vjEi21XfNV1bu0wqjjM=";
    };
  };
  source =
    sources.${stdenv.hostPlatform.system}
      or (throw "herdr-core: no upstream release for ${stdenv.hostPlatform.system}");
in
stdenv.mkDerivation {
  pname = "herdr-core";
  inherit version;

  src = fetchurl {
    inherit (source) url hash;
  };

  sourceRoot = ".";
  dontConfigure = true;
  dontBuild = true;
  dontStrip = true;

  installPhase = ''
    runHook preInstall
    install -Dm755 herdr-core $out/bin/herdr-core
    ln -s herdr-core $out/bin/hc
    install -Dm644 LICENSE THIRD-PARTY-NOTICES -t $out/share/licenses/herdr-core
    runHook postInstall
  '';

  meta = {
    description = "Persistent terminal and coding agent backend for Herdr";
    homepage = "https://github.com/herdrdev/herdr-core";
    license = lib.licenses.asl20;
    platforms = lib.attrNames sources;
    mainProgram = "herdr-core";
    sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
}
