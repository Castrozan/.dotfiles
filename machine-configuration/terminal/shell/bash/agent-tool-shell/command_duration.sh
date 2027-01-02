#!/usr/bin/env bash

AGENT_COMMAND_DURATION_REPORT_THRESHOLD_MILLISECONDS=1000
AGENT_COMMAND_HEAVY_PROCESSOR_SECONDS=30
MACOS_HEAVY_THERMAL_PRESSURE=2

watch_agent_command() {
	local parent_process_name
	if [[ $PPID == "${CLAUDE_PID:-}" ]]; then
		parent_process_name=claude
	elif [[ -r /proc/$PPID/comm ]]; then
		read -r parent_process_name <"/proc/$PPID/comm"
	else
		parent_process_name=$(ps -o comm= -p "$PPID" 2>/dev/null)
	fi
	case "${parent_process_name##*/}" in
	claude | opencode | opencode-pty | .opencode-wrapp* | pi)
		give_way_to_the_user "$@"
		AGENT_COMMAND_STARTED=$EPOCHREALTIME
		trap 'set +e; report_agent_command_duration; report_heavy_command_on_a_hot_mac; show_memory_guard_notice' EXIT
		;;
	codex | grok)
		give_way_to_the_user "$@"
		trap 'set +e; report_heavy_command_on_a_hot_mac; show_memory_guard_notice' EXIT
		;;
	esac
}

give_way_to_the_user() {
	local login_option=()
	if [[ -n ${AGENT_COMMAND_GIVES_WAY:-} ]]; then
		unset AGENT_COMMAND_GIVES_WAY
	elif [[ $OSTYPE == darwin* && $- == hBc && -n ${BASH_EXECUTION_STRING:-} ]]; then
		shopt -q login_shell && login_option=(-l)
		shopt -s execfail
		AGENT_COMMAND_GIVES_WAY=1 exec /usr/sbin/taskpolicy -c utility "$BASH" "${login_option[@]}" -c "$BASH_EXECUTION_STRING" "$0" "$@"
		shopt -u execfail
	fi
}

show_memory_guard_notice() {
	[[ -r /var/run/memory-guard/$$ ]] && cat "/var/run/memory-guard/$$" >&2
}

report_agent_command_duration() {
	local finished=$EPOCHREALTIME
	local elapsed_milliseconds=$(((${finished/[.,]/} - ${AGENT_COMMAND_STARTED/[.,]/}) / 1000))
	((elapsed_milliseconds >= AGENT_COMMAND_DURATION_REPORT_THRESHOLD_MILLISECONDS)) || return 0
	printf '[took %d.%ds]\n' $((elapsed_milliseconds / 1000)) $((elapsed_milliseconds % 1000 / 100)) >&2
}

report_heavy_command_on_a_hot_mac() {
	((BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1] >= 503)) && [[ $OSTYPE == darwin* ]] || return 0
	local IFS=' ' used_by_children thermal_pressure duration processor_seconds=0
	used_by_children=${ times;}
	for duration in ${used_by_children##*$'\n'}; do
		duration=${duration%%[.,]*}
		processor_seconds=$((processor_seconds + ${duration%m*} * 60 + ${duration#*m}))
	done
	((processor_seconds >= AGENT_COMMAND_HEAVY_PROCESSOR_SECONDS)) || return 0
	thermal_pressure=$(/usr/bin/notifyutil -g com.apple.system.thermalpressurelevel)
	((${thermal_pressure##* } >= MACOS_HEAVY_THERMAL_PRESSURE)) || return 0
	printf '[heat] This command used %d s of processor time while this Mac is overheated and lags for the user. Run the next heavy one on an idle machine over ssh.\n' "$processor_seconds" >&2
}

if [[ -n ${EPOCHREALTIME:-} ]]; then
	watch_agent_command "$@"
fi
