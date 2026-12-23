#!/usr/bin/env bash

workModeStateFile="$HOME/.local/state/work-mode/enabled"

case "${1:-status}" in
on)
	mkdir -p "$(dirname "$workModeStateFile")"
	touch "$workModeStateFile"
	echo "on"
	;;
off)
	rm -f "$workModeStateFile"
	echo "off"
	;;
status)
	if [ -e "$workModeStateFile" ]; then echo "on"; else echo "off"; fi
	;;
require)
	[ -e "$workModeStateFile" ] && exit 0
	"${HAMMERSPOON_COMMAND:-/opt/homebrew/bin/hs}" -q -t 2 -c 'hs.alert.show("Work mode is off. Run: work-mode on")' >/dev/null 2>&1 || true
	exit 1
	;;
*)
	echo "usage: work-mode [on|off|status|require]" >&2
	exit 2
	;;
esac
