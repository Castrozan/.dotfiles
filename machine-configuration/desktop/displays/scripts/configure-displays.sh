#!/usr/bin/env bash

echo "configuring display settings..." >&2

USER_UUID=$("$TIMEOUT_BINARY_PATH" 5 /usr/bin/dscl . -read "/Users/$USERNAME" GeneratedUID | /usr/bin/awk '{print $2}')

/usr/bin/defaults write /Library/Preferences/com.apple.BezelServices dAuto -bool true

/usr/bin/defaults write /var/root/Library/Preferences/com.apple.CoreBrightness.plist \
	"CBUser-${USER_UUID}" \
	-dict-add CBBlueReductionStatus \
	'
  <dict>
    <key>AutoBlueReductionEnabled</key><integer>1</integer>
    <key>BlueReductionAvailable</key><integer>1</integer>
    <key>BlueReductionEnabled</key><integer>0</integer>
    <key>BlueReductionMode</key><integer>0</integer>
    <key>BlueReductionSunScheduleAllowed</key><true/>
    <key>BlueLightReductionSchedule</key>
    <dict>
      <key>DayStartHour</key><integer>7</integer>
      <key>DayStartMinute</key><integer>0</integer>
      <key>NightStartHour</key><integer>22</integer>
      <key>NightStartMinute</key><integer>0</integer>
    </dict>
    <key>Version</key><integer>1</integer>
  </dict>
  '

/usr/bin/defaults write /var/root/Library/Preferences/com.apple.CoreBrightness.plist \
	"Keyboard Dim Time" -int 0

/usr/bin/killall cfprefsd 2>/dev/null || true

aocOverrideDirectory=/Library/Displays/Contents/Resources/Overrides/DisplayVendorID-5e3
aocOverridePath="$aocOverrideDirectory/DisplayProductID-b403"
aocProfileArguments=()
if ! /usr/bin/cmp -s "$AOC_OVERRIDE_SOURCE" "$aocOverridePath"; then
	/usr/bin/install -d -m 755 "$aocOverrideDirectory"
	/usr/bin/install -m 644 "$AOC_OVERRIDE_SOURCE" "$aocOverridePath"
	aocProfileArguments+=(--reinitialize)
fi

aocProfileUserId=$(/usr/bin/id -u "$USERNAME")
macosVersion=$(/usr/bin/sw_vers -productVersion)
if minimumMacos=$(/usr/bin/plutil -extract LSMinimumSystemVersion raw /Applications/BetterDisplay.app/Contents/Info.plist) &&
	/bin/zsh -fc 'autoload -Uz +X is-at-least && ! is-at-least "$1" "$2"' -- "$minimumMacos" "$macosVersion"; then
	echo "AOC profile unchanged. BetterDisplay requires macOS $minimumMacos, installed $macosVersion." >&2
elif /bin/launchctl print "gui/$aocProfileUserId" >/dev/null 2>&1; then
	/bin/launchctl asuser "$aocProfileUserId" /usr/bin/sudo -H -u "$USERNAME" \
		"$AOC_PROFILE_COMMAND" "${aocProfileArguments[@]}"
else
	echo "AOC profile will be configured at user login." >&2
fi
