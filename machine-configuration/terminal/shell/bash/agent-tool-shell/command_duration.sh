#!/usr/bin/env bash

AGENT_COMMAND_DURATION_REPORT_THRESHOLD_MILLISECONDS=1000

watch_agent_command() {
	local parent_process_name
	if [[ -r /proc/$PPID/comm ]]; then
		read -r parent_process_name <"/proc/$PPID/comm"
	else
		parent_process_name=$(ps -o comm= -p "$PPID" 2>/dev/null)
	fi
	case "${parent_process_name##*/}" in
	claude | opencode | .opencode-wrapp* | pi)
		AGENT_COMMAND_STARTED=$EPOCHREALTIME
		trap 'report_agent_command_duration; show_memory_guard_notice' EXIT
		;;
	codex | grok) trap show_memory_guard_notice EXIT ;;
	esac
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

if [[ -n ${EPOCHREALTIME:-} ]]; then
	watch_agent_command
fi
