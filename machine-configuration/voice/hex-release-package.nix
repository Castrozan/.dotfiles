{
  pkgs,
  lib,
  hexSource,
}:
let
  version = "3.8.1";
  dynamicallyLoadedLibraries = with pkgs; [
    vulkan-loader
    openblas
    alsa-lib
    wayland
    libxkbcommon
    fontconfig
    libxcb
    libx11
    libxcursor
    libxi
    pipewire
    libva
  ];
  alsaPluginDirectory = pkgs.symlinkJoin {
    name = "hex-alsa-plugins";
    paths = [
      "${pkgs.pipewire}/lib/alsa-lib"
      "${pkgs.alsa-plugins}/lib/alsa-lib"
    ];
  };
  runtimeCommands = with pkgs; [
    curl
    wl-clipboard
    wtype
    ffmpeg-headless
  ];
in
pkgs.stdenv.mkDerivation {
  pname = "hex";
  inherit version;

  src = pkgs.fetchurl {
    url = "https://github.com/anomalyco/hex/releases/download/v${version}/hex-${version}-linux-x64";
    hash = "sha256-lfi1AGkb6QjJ5QHyuiDMh13r1ymr2fdLqyqkV8ssx+U=";
  };

  dontUnpack = true;

  nativeBuildInputs = with pkgs; [
    autoPatchelfHook
    autoAddDriverRunpath
    makeWrapper
  ];

  buildInputs = with pkgs; [
    openssl
    libxkbcommon
    stdenv.cc.cc.lib
    vulkan-loader
    alsa-lib
  ];

  installPhase = ''
    runHook preInstall
    install -Dm755 $src $out/bin/hex
    install -Dm644 ${hexSource}/packaging/anomaly.hex.desktop $out/share/applications/anomaly.hex.desktop
    substituteInPlace $out/share/applications/anomaly.hex.desktop --replace-fail '@HEX_BIN@' "$out/bin/hex"
    install -Dm644 ${hexSource}/THIRD_PARTY_NOTICES.md $out/share/licenses/hex/THIRD_PARTY_NOTICES.md
    mkdir -p $out/share/icons
    cp -R ${hexSource}/packaging/linux/icons/hicolor $out/share/icons/hicolor
    runHook postInstall
  '';

  postFixup = ''
    wrapProgram $out/bin/hex \
      --prefix PATH : ${lib.makeBinPath runtimeCommands} \
      --prefix LD_LIBRARY_PATH : ${lib.makeLibraryPath dynamicallyLoadedLibraries} \
      --set ALSA_PLUGIN_DIR ${alsaPluginDirectory}
  '';

  meta = {
    description = "Local-first voice dictation, upstream's prebuilt Linux release";
    homepage = "https://anoma.ly/hex/";
    license = lib.licenses.mit;
    mainProgram = "hex";
    platforms = [ "x86_64-linux" ];
    sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
}
