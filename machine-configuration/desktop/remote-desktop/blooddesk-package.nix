{
  inputs,
  pkgs,
  renderDevice,
}:
let
  inherit (pkgs) lib;
  runtimeLibraries = with pkgs; [
    libx11
    libxext
    libxfixes
    libxtst
    openssl
    pipewire
    systemdLibs
  ];
  runtimeTools = with pkgs; [
    coreutils
    ffmpeg
    gnugrep
    wl-clipboard
    wtype
  ];
in
inputs.blood-nix.lib.${pkgs.stdenv.hostPlatform.system}.buildBloodPackage {
  pname = "blooddesk";
  version = "3.4.11";
  src = pkgs.fetchFromGitHub {
    owner = "Dafenxz0";
    repo = "blooddesk";
    rev = "a27f9e283a6e15d2adc6ba7224e70601500ce144";
    hash = "sha256-XoTbe1MDvxOmB9mk1+GPK8FA3pLWoSTMru3waDAgZ+s=";
  };
  lockFile = ./blooddesk-package.lock;
  patches = [ ./wayland-text-and-lost-screen.patch ];
  doCheck = false;
  nativeBuildInputs = [ pkgs.makeWrapper ];
  postPatch = ''
    substituteInPlace native/platform_posix.c --replace-fail /dev/dri/renderD128 ${renderDevice}
    mkdir -p native/include
    cp -r --no-preserve=mode ${pkgs.pipewire.dev}/include/{pipewire-0.3,spa-0.2} native/include/
    cp -r --no-preserve=mode ${lib.getDev pkgs.systemdLibs}/include/systemd native/include/pipewire-0.3/
    substituteInPlace package.blood \
      --replace-fail /usr/include/pipewire-0.3 native/include/pipewire-0.3 \
      --replace-fail /usr/include/spa-0.2 native/include/spa-0.2
  '';
  postInstall = ''
    grep -Fqa org.freedesktop.portal.ScreenCast $out/bin/blooddesk
    wrapProgram $out/bin/blooddesk \
      --set LD_LIBRARY_PATH ${lib.makeLibraryPath runtimeLibraries} \
      --set PATH ${lib.makeBinPath runtimeTools}
  '';
}
