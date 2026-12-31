#!/usr/bin/env bash

server_arguments=()
if [[ -n "${REX_AGENT_RESUME_SERVER:-}" ]]; then
	server_arguments=(--server "$REX_AGENT_RESUME_SERVER")
fi

read_recent_block_lines() {
	local block_id=$1
	shift
	local line_count=+1
	while [[ $# -gt 0 ]]; do
		case $1 in
		--lines)
			line_count=$2
			shift 2
			;;
		*)
			shift
			;;
		esac
	done
	"$REX_COMMAND_LINE" "${server_arguments[@]}" capture --block "$block_id" --unwrap --trim | tail -n "$line_count"
}

case "${1:-} ${2:-}" in
"pane read")
	read_recent_block_lines "${@:3}"
	;;
"pane send-text")
	"$REX_COMMAND_LINE" "${server_arguments[@]}" send --block "$3" "$4"
	;;
*)
	echo "herdr-pane-command-line-over-rex: unsupported herdr command: $*" >&2
	exit 64
	;;
esac
