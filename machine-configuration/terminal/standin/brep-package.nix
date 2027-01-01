{
  blood,
  callPackage,
  fetchFromGitHub,
  lib,
  llvmPackages,
}:
let
  src = fetchFromGitHub {
    owner = "maria-rcks";
    repo = "brep";
    rev = "f751330c9eb5e1ab5e60f2c2b399125ae4e2eb76";
    hash = "sha256-eEyqjFePEbtvHKg7cFEQHZn/F1k+JQl9QQKvfICqoXA=";
  };

  musl = callPackage ./static-musl-package.nix {
    buildScript = "${
      fetchFromGitHub {
        owner = "maria-rcks";
        repo = "burl";
        rev = "e964f3115249fc73f7b2d91dc4baa69d904f94c4";
        hash = "sha256-oq1P28XXRR4lxAqxFrHCOojUP/43+APyG/+LrLZEcss=";
      }
    }/static/musl.sh";
  };
in
(blood.buildBloodPackage {
  pname = "brep";
  version = "0-unstable-2027-01-01";
  inherit src;
  lockFile = ./brep-package.lock;
  entry = "gnugrep.main";
  doCheck = false;
  nativeBuildInputs = [ llvmPackages.lld ];
  postPatch = ''
    substituteInPlace build --replace-fail 'blood pkg fetch > /dev/null' ""
    substituteInPlace grep/package.blood rg/package.blood --replace-fail 'tag: "v0.0.28"' 'tag: "v0.0.30"'
    substituteInPlace workspace.blood --replace-fail 'toolchain: "0.0.28"' 'toolchain: "0.0.30"'
  '';
  hardeningDisable = [ "all" ];
}).overrideAttrs
  {
    patches = [ ./brep-behind-standin.patch ];
    MUSL = "${musl}/lib";
    dontStrip = true;
    buildPhase = ''
      runHook preBuild
      ONLY=grep bash build
      ONLY=find bash build
      runHook postBuild
    '';
    installPhase = ''
      runHook preInstall
      install -Dm755 dist/linux-x86_64/grep "$out/bin/brep"
      install -Dm755 dist/linux-x86_64/find "$out/bin/brep-find"
      runHook postInstall
    '';
    meta = {
      description = "GNU grep and find, rewritten in Blood";
      homepage = "https://github.com/maria-rcks/brep";
      license = lib.licenses.gpl3Plus;
      mainProgram = "brep";
      platforms = [ "x86_64-linux" ];
    };
  }
