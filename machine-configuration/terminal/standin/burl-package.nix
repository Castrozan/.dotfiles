{
  blood,
  callPackage,
  cmake,
  curl,
  fetchFromGitHub,
  fetchurl,
  gcc,
  lib,
  linuxHeaders,
  llvmPackages,
  ninja,
  perl,
}:
let
  src = fetchFromGitHub {
    owner = "maria-rcks";
    repo = "burl";
    rev = "e964f3115249fc73f7b2d91dc4baa69d904f94c4";
    hash = "sha256-oq1P28XXRR4lxAqxFrHCOojUP/43+APyG/+LrLZEcss=";
  };

  musl = callPackage ./static-musl-package.nix { buildScript = "${src}/static/musl.sh"; };

  gccHeaders = "${gcc.cc}/include/c++/${gcc.cc.version}";

  tls = llvmPackages.stdenv.mkDerivation {
    pname = "burl-aws-lc";
    version = "5.19.0";
    inherit src;
    awsLc = fetchurl {
      url = "https://github.com/aws/aws-lc/archive/refs/tags/v5.19.0.tar.gz";
      hash = "sha256-wRgGtbU8eBkW0x4elmumjudtXD7DDgsR+rJXAnNqKSk=";
    };
    nativeBuildInputs = [
      cmake
      ninja
      perl
    ];
    env.MUSL_INCLUDE = "${musl}/include";
    hardeningDisable = [ "all" ];
    dontConfigure = true;
    dontFixup = true;
    postPatch = ''
      substituteInPlace tls/build.sh \
        --replace-fail 'all="-ffunction' 'all="-Qunused-arguments -ffunction' \
        --replace-fail '$(ls /usr/include/c++ | sort -V | tail -1)' '${gcc.cc.version}' \
        --replace-fail '/usr/include/c++/$v' '${gccHeaders}' \
        --replace-fail '/usr/include/$a-linux-gnu/c++/$v' \
          '${gccHeaders}/${llvmPackages.stdenv.hostPlatform.config}' \
        --replace-fail '/usr/include/linux' '${linuxHeaders}/include/linux' \
        --replace-fail '/usr/include/asm-generic' '${linuxHeaders}/include/asm-generic' \
        --replace-fail '"/usr/include/$a-linux-gnu/asm"' '"${linuxHeaders}/include/asm"'
    '';
    buildPhase = ''
      runHook preBuild
      mkdir -p "$out"
      cp "$awsLc" "$out/aws-lc.tar.gz"
      bash tls/build.sh "$out"
      runHook postBuild
    '';
    installPhase = ''
      runHook preInstall
      rm -rf "$out/aws-lc.tar.gz" "$out/build.log" "$out/shim" "$out/linux" "$out/src"
      runHook postInstall
    '';
  };
in
(blood.buildBloodPackage {
  pname = "burl";
  version = "0-unstable-2026-12-31";
  inherit src;
  lockFile = ./burl-package.lock;
  entry = "burl.main";
  doCheck = false;
  nativeBuildInputs = [ llvmPackages.lld ];
  hardeningDisable = [ "all" ];
}).overrideAttrs
  {
    MUSL_DIR = "${musl}";
    TLS_DIR = "${tls}";
    patches = [ ./burl-behind-standin.patch ];
    dontStrip = true;
    postPatch = ''
      substituteInPlace package.blood --replace-fail 'toolchain: "0.0.28"' 'toolchain: "0.0.30"'
      substituteInPlace build.sh \
        --replace-fail 'blood pkg fetch > /dev/null' "" \
        --replace-fail '(static/musl.sh "$c" && MUSL_INCLUDE=$(realpath "$c/include") tls/build.sh "$t") & tls=$!' "" \
        --replace-fail 'wait $tls' ""
      substituteInPlace src/request.blood --replace-fail '"8.14.1"' '"${curl.version}"'
    '';
    buildPhase = ''
      runHook preBuild
      bash build.sh
      runHook postBuild
    '';
    installPhase = ''
      runHook preInstall
      install -Dm755 out/curl "$out/bin/burl"
      runHook postInstall
    '';
    meta = {
      description = "curl for HTTP and HTTPS, written in Blood";
      homepage = "https://github.com/maria-rcks/burl";
      license = lib.licenses.mit;
      mainProgram = "burl";
      platforms = [ "x86_64-linux" ];
    };
  }
