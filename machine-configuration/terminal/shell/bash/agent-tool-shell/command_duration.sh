#!/usr/bin/env bash

AGENT_COMMAND_DURATION_REPORT_THRESHOLD_MILLISECONDS=1000

agent_harness_is_parent_process() {
	local parent_process_name
	if [[ -r /proc/$PPID/comm ]]; then
		read -r parent_process_name <"/proc/$PPID/comm"
	else
		parent_process_name=$(ps -o comm= -p "$PPID" 2>/dev/null)
	fi
	case "${parent_process_name##*/}" in
	claude | opencode | .opencode-wrapp* | pi) return 0 ;;
	esac
	return 1
}

report_agent_command_duration() {
	local finished=$EPOCHREALTIME
	local elapsed_milliseconds=$(((${finished/[.,]/} - ${AGENT_COMMAND_STARTED/[.,]/}) / 1000))
	((elapsed_milliseconds >= AGENT_COMMAND_DURATION_REPORT_THRESHOLD_MILLISECONDS)) || return 0
	printf '[took %d.%ds]\n' $((elapsed_milliseconds / 1000)) $((elapsed_milliseconds % 1000 / 100)) >&2
}

if [[ -n ${EPOCHREALTIME:-} ]] && agent_harness_is_parent_process; then
	AGENT_COMMAND_STARTED=$EPOCHREALTIME
	trap report_agent_command_duration EXIT
fi
