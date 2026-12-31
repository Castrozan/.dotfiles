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
  inherit (import ./blooddesk-source.nix { inherit pkgs; }) version src;
  lockFile = ./blooddesk-package.lock;
  patches = [
    ./wayland-text-and-lost-screen.patch
    ./slow-link.patch
  ];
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
