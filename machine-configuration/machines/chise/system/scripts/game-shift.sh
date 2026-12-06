#!/usr/bin/env bash

acpi_call_path=/proc/acpi/call
cpu_boost_path=/sys/devices/system/cpu/cpufreq/boost

print_usage() {
	printf 'usage: game-shift [toggle|on|off|status]\n'
	printf '  toggle  flip Dell G-mode (default)\n'
	printf '  on|off  set Dell G-mode; exits 0 when the requested state holds\n'
	printf '  status  print the state; exits 0 when G-mode is on, 1 when off\n'
	printf 'Needs root. CPU boost follows G-mode.\n'
}

call_acpi() {
	printf '%s\n' "$1" >"$acpi_call_path"
	tr -d '\0' <"$acpi_call_path"
}

g_mode_is_on() {
	[[ "$(call_acpi '\_SB.AMW3.WMAX 0 0x25 { 2, 0, 0, 0}')" != "0x0" ]]
}

toggle_g_mode() {
	call_acpi '\_SB.AMW3.WMAX 0 0x25 { 1, 0, 0, 0}' >/dev/null
	call_acpi '\_SB.PCI0.LPC0.EC0._Q14' >/dev/null
}

apply_cpu_boost_and_report() {
	if g_mode_is_on; then
		printf '1\n' >"$cpu_boost_path"
		printf 'gmode is ON\n'
	else
		printf '0\n' >"$cpu_boost_path"
		printf 'gmode is OFF\n'
	fi
}

requested_action="${1:-toggle}"

case "$requested_action" in
-h | --help | help)
	print_usage
	exit 0
	;;
toggle | on | off | status) ;;
*)
	print_usage >&2
	exit 2
	;;
esac

modprobe acpi_call

case "$requested_action" in
status)
	if g_mode_is_on; then
		printf 'gmode is ON\n'
	else
		printf 'gmode is OFF\n'
		exit 1
	fi
	;;
toggle)
	toggle_g_mode
	apply_cpu_boost_and_report
	;;
on)
	g_mode_is_on || toggle_g_mode
	apply_cpu_boost_and_report
	g_mode_is_on
	;;
off)
	if g_mode_is_on; then
		toggle_g_mode
	fi
	apply_cpu_boost_and_report
	! g_mode_is_on
	;;
esac
