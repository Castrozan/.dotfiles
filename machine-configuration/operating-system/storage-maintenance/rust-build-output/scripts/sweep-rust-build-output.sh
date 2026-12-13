#!/usr/bin/env bash
set -u

unused_days="$1"
largest_size_per_project="$2"
largest_size_gigabytes_per_build_output="$3"
shift 3
skipped_home_directory_names=" $* "

sweep_roots=()
for home_directory in "$HOME"/*/; do
	[[ "$skipped_home_directory_names" == *" $(basename "$home_directory") "* ]] && continue
	sweep_roots+=("${home_directory%/}")
done
[[ ${#sweep_roots[@]} -eq 0 ]] && exit 0

cargo-sweep sweep --recursive --time "$unused_days" "${sweep_roots[@]}"
cargo-sweep sweep --recursive --maxsize "$largest_size_per_project" "${sweep_roots[@]}"
exec python3 "$(dirname "$0")/remove_expired_cargo_build_output.py" \
	--unused-days "$unused_days" \
	--largest-size-gigabytes "$largest_size_gigabytes_per_build_output" \
	"${sweep_roots[@]}"
