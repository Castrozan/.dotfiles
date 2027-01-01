{
  fetchurl,
  lib,
  llvmPackages,
  perl,
  buildScript,
}:
llvmPackages.stdenv.mkDerivation {
  pname = "static-musl";
  version = "1.2.6";
  src = fetchurl {
    url = "https://musl.libc.org/releases/musl-1.2.6.tar.gz";
    hash = "sha256-1YX9O2E8ZhUfwySejtRPdwIMtebB5jWmFtP5+CRgUSo=";
  };
  nativeBuildInputs = [
    llvmPackages.lld
    perl
  ];
  hardeningDisable = [ "all" ];
  dontUnpack = true;
  dontConfigure = true;
  dontFixup = true;
  buildPhase = ''
    runHook preBuild
    mkdir -p "$out"
    cp "$src" "$out/musl.tar.gz"
    bash ${buildScript} "$out"
    runHook postBuild
  '';
  installPhase = ''
    runHook preInstall
    rm -f "$out/musl.tar.gz" "$out/build.log"
    runHook postInstall
  '';
  meta.platforms = lib.platforms.linux;
}
