{ pkgs, ... }:
let
  version = "0.9.5";
  forkRelease = "v${version}-castrozan.1";
  releaseAssets = {
    x86_64-linux = {
      name = "herdr-linux-x86_64";
      hash = "sha256-w/QfSfHXa3m52m+nEi6Inn/EH83LA1lO03KURZK4RO4=";
    };
    aarch64-darwin = {
      name = "herdr-macos-aarch64";
      hash = "sha256-qUKJcs4g5b2wgkCGsnADsvfJgtf9akejFpGvsaz16yA=";
    };
  };
  releaseAsset = releaseAssets.${pkgs.stdenv.hostPlatform.system};
in
pkgs.stdenvNoCC.mkDerivation {
  pname = "herdr";
  inherit version;

  src = pkgs.fetchurl {
    url = "https://github.com/Castrozan/herdr/releases/download/${forkRelease}/${releaseAsset.name}";
    inherit (releaseAsset) hash;
  };

  dontUnpack = true;

  installPhase = ''
    runHook preInstall
    install -Dm755 $src $out/bin/herdr
    runHook postInstall
  '';

  meta = {
    description = "Terminal workspace manager for AI coding agents, prebuilt from the Castrozan fork";
    homepage = "https://github.com/Castrozan/herdr";
    license = pkgs.lib.licenses.asl20;
    mainProgram = "herdr";
    platforms = builtins.attrNames releaseAssets;
    sourceProvenance = [ pkgs.lib.sourceTypes.binaryNativeCode ];
  };
}
