{ inputs, pkgs }:
let
  inherit (import ./blooddesk-source.nix { inherit pkgs; }) version src;
  bundleIdentifier = "com.dotfiles.blooddesk";
  informationPropertyList = pkgs.writeText "blooddesk-Info.plist" (
    pkgs.lib.generators.toPlist { escape = true; } {
      CFBundleIdentifier = bundleIdentifier;
      CFBundleName = "BloodDesk";
      CFBundleDisplayName = "BloodDesk";
      CFBundleExecutable = "blooddesk";
      CFBundlePackageType = "APPL";
      CFBundleShortVersionString = version;
      CFBundleVersion = version;
      LSUIElement = true;
    }
  );
in
inputs.blood-nix.lib.${pkgs.stdenv.hostPlatform.system}.buildBloodPackage {
  pname = "blooddesk";
  inherit version src;
  lockFile = ./blooddesk-package.lock;
  patches = [
    ./mac-host.patch
    ./slow-link.patch
  ];
  doCheck = false;
  postFixup = ''
    contents=$out/Applications/BloodDesk.app/Contents
    mkdir -p $contents/MacOS
    mv $out/bin/blooddesk $contents/MacOS/blooddesk
    cp ${informationPropertyList} $contents/Info.plist
    /usr/bin/codesign --force --sign - --identifier ${bundleIdentifier} \
      -r='designated => identifier "${bundleIdentifier}"' $out/Applications/BloodDesk.app
    printf '#!/bin/sh\nexec "%s" "$@"\n' "$contents/MacOS/blooddesk" > $out/bin/blooddesk
    chmod +x $out/bin/blooddesk
  '';
}
