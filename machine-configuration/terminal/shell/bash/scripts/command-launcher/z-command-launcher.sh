#!/usr/bin/env bash

z_subdirectory_matching() {
	local matched_directory directory_keyword candidate_directory candidate_name best_name best_rank candidate_rank
	matched_directory=$(__zoxide_pwd) || return 1
	for directory_keyword in "$@"; do
		directory_keyword=${directory_keyword,,}
		best_name='' best_rank=3
		for candidate_directory in "${matched_directory%/}"/*/; do
			[[ -d $candidate_directory ]] || continue
			candidate_name=${candidate_directory%/}
			candidate_name=${candidate_name##*/}
			case ${candidate_name,,} in
			"$directory_keyword") candidate_rank=0 ;;
			"$directory_keyword"*) candidate_rank=1 ;;
			*"$directory_keyword"*) candidate_rank=2 ;;
			*) continue ;;
			esac
			if ((candidate_rank < best_rank || (candidate_rank == best_rank && ${#candidate_name} < ${#best_name}))); then
				best_name=$candidate_name best_rank=$candidate_rank
			fi
		done
		[[ -n $best_name ]] || return 1
		matched_directory=${matched_directory%/}/$best_name
	done
	printf '%s\n' "$matched_directory"
}

z() {
	local first_directory_argument="${1-}"
	if [[ $# -eq 0 || $first_directory_argument == -* || ($# -eq 1 && -d $first_directory_argument) || ${*: -1} == "${__zoxide_z_prefix?}"?* ]]; then
		__zoxide_z "$@"
		return $?
	fi
	local directory_keyword
	for directory_keyword in "$@"; do
		if [[ $directory_keyword == */* ]]; then
			__zoxide_z "$@"
			return $?
		fi
	done
	__zoxide_doctor
	local directory_query_output directory_query_status=0
	directory_query_output=$(command zoxide query --exclude "$(__zoxide_pwd)" -- "$@" 2>&1) || directory_query_status=$?
	if [[ $directory_query_status -eq 0 ]]; then
		__zoxide_cd "$directory_query_output"
	elif [[ $directory_query_output == 'zoxide: no match found' ]]; then
		if ! type -t -- "$1" >/dev/null && directory_query_output=$(z_subdirectory_matching "$@"); then
			__zoxide_cd "$directory_query_output"
		else
			cx "$@"
		fi
	else
		printf '%s\n' "$directory_query_output" >&2
		return "$directory_query_status"
	fi
}
