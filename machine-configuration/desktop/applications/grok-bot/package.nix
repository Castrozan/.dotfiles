{ pkgs, lib }:
let
  pname = "grok-bot";
  version = "1.3.0";
  buildId = "bfb372966cec77c6ec2750957965f2a2268da17d";
  src = pkgs.fetchurl {
    url = "https://downloads.cursor.com/grokbot/stable/${buildId}/linux/x64/Grok_Bot_${version}.AppImage";
    hash = "sha256-XXL/SBLjND6wBTk626akzY5Qgjm1giLWkZzgQmeYNeY=";
  };
  extracted = pkgs.appimageTools.extract { inherit pname version src; };
in
pkgs.appimageTools.wrapType2 {
  inherit pname version src;
  extraInstallCommands = ''
    install -Dm444 ${extracted}/grok-bot.desktop "$out/share/applications/grok-bot.desktop"
    substituteInPlace "$out/share/applications/grok-bot.desktop" \
      --replace-fail "Exec=AppRun --no-sandbox -- %U" "Exec=$out/bin/grok-bot -- %U"
    cp -r ${extracted}/usr/share/icons "$out/share/"
  '';
  meta = {
    description = "Grok Bot desktop agent";
    homepage = "https://x.ai/bot";
    license = lib.licenses.unfree;
    platforms = [ "x86_64-linux" ];
    mainProgram = "grok-bot";
  };
}
