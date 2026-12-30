{ pkgs }:
let
  inherit (pkgs) lib;
in
pkgs.stdenv.mkDerivation (finalAttributes: {
  pname = "brex";
  version = "0.4.0";

  src = pkgs.fetchurl {
    url = "https://github.com/vieitesss/brex/releases/download/v${finalAttributes.version}/brex_linux_x86_64.tar.gz";
    sha256 = "070ace0311b43fc27090e800652862cf96dc17ff4b81608512dc4bdbf8a93a7a";
  };

  nativeBuildInputs = [
    pkgs.autoPatchelfHook
    pkgs.makeWrapper
  ];

  buildInputs = [
    pkgs.fontconfig
    pkgs.freetype
    pkgs.harfbuzz
    pkgs.libxkbcommon
    pkgs.stdenv.cc.cc.lib
    pkgs.wayland
    pkgs.xorg.libxcb
  ];

  appendRunpaths = [
    (lib.makeLibraryPath [
      pkgs.vulkan-loader
      pkgs.wayland
    ])
  ];

  dontConfigure = true;
  dontBuild = true;
  dontStrip = true;

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin"
    cp -r lib share "$out/"
    makeWrapper "$out/lib/brex/brex" "$out/bin/brex" \
      --suffix PATH : ${
        lib.makeBinPath [
          pkgs.fontconfig
          pkgs.xdg-utils
        ]
      }
    runHook postInstall
  '';

  meta = {
    description = "Native Linux client for Rex";
    homepage = "https://github.com/vieitesss/brex";
    license = lib.licenses.mit;
    mainProgram = "brex";
    platforms = [ "x86_64-linux" ];
    sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
})
