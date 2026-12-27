{
  lib,
  username,
  ...
}:
let
  guiDomainDisabledAppleAgentLabels = [
    "com.apple.rcd"
    "com.apple.AMPLibraryAgent"
    "com.apple.AMPArtworkAgent"
    "com.apple.AMPDeviceDiscoveryAgent"
    "com.apple.AMPDevicesAgent"
    "com.apple.AMPSystemPlayerAgent"
    "com.apple.amp.mediasharingd"
    "com.apple.mediaremoteagent"
    "com.apple.videosubscriptionsd"
    "com.apple.itunescloudd"
    "com.apple.photoanalysisd"
    "com.apple.photolibraryd"
    "com.apple.mediaanalysisd"
    "com.apple.suggestd"
    "com.apple.siriactionsd"
    "com.apple.bird"
    "com.apple.cloudd"
    "com.apple.commerce"
    "com.apple.Spotlight"
  ];

  systemDomainDisabledAppleDaemonLabels = [
    "com.apple.mediaremoted"
    "com.apple.musicd"
    "com.apple.cloudd"
  ];

  disableUnlessAlreadyDisabled =
    domain:
    lib.concatMapStringsSep "\n" (label: ''
      case "$alreadyDisabledAppleServices" in
      *'"${label}" => disabled'*) ;;
      *)
        /bin/launchctl disable "${domain}/${label}" || true
        /bin/launchctl bootout "${domain}/${label}" 2>/dev/null || true
        ;;
      esac
    '');
in
{
  system.activationScripts.postActivation.text = lib.mkAfter ''
    echo "disabling unused Apple background agents (Music/TV/media, iCloud, Photos, App Store, Siri/Shortcuts, Spotlight)..." >&2
    appleBackgroundAgentOwnerUserId=$(/usr/bin/id -u ${lib.escapeShellArg username})
    alreadyDisabledAppleServices=$(/bin/launchctl print-disabled "gui/$appleBackgroundAgentOwnerUserId" || true)
    ${disableUnlessAlreadyDisabled "gui/$appleBackgroundAgentOwnerUserId" guiDomainDisabledAppleAgentLabels}
    alreadyDisabledAppleServices=$(/bin/launchctl print-disabled system || true)
    ${disableUnlessAlreadyDisabled "system" systemDomainDisabledAppleDaemonLabels}
  '';
}
