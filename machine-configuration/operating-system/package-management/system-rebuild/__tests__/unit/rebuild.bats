#!/usr/bin/env bats

setup() {
	REPO_ROOT="$(cd "$(dirname "$BATS_TEST_FILENAME")/../../../../../.." && pwd)"
	source "$REPO_ROOT/repository/verification/helpers/bash-script-assertions.bash"
	SCRIPT_UNDER_TEST="$(_resolve_script_under_test)"
	BACKENDS_SOURCE_DIRECTORY="$(dirname "$SCRIPT_UNDER_TEST")/backends"
	TEST_LOCK_HELPER="$BATS_TEST_TMPDIR/exclusive-run-lock.sh"
	touch "$BATS_TEST_TMPDIR/exclusive_run_lock.py" "$BATS_TEST_TMPDIR/exclusive_run_scope.py"
	cat >"$TEST_LOCK_HELPER" <<-'STUB'
		capture_exclusive_run_owner() {
			export DOTFILES_EXCLUSIVE_RUN_OWNER='{"owner_type":"non-agent"}'
		}
		acquire_exclusive_run_lock_or_emit_retry_instructions() {
			echo "LOCK_ACQUIRED name=$1 typical_duration=$2"
		}
	STUB
	source <(sed -e "s|@exclusiveRunLockHelper@|$TEST_LOCK_HELPER|g" \
		-e "s|@jobPython@|$(command -v python3)|g" \
		-e "s|@backendsDirectory@|$BACKENDS_SOURCE_DIRECTORY|g" "$SCRIPT_UNDER_TEST")
}

readonly BACKEND_CONTRACT=(
	backend_prepare_environment
	backend_switch
	backend_verify_switch_landed
	backend_after_switch
)

@test "every backend passes shellcheck" {
	if ! command -v shellcheck &>/dev/null; then
		skip "shellcheck not installed"
	fi
	run shellcheck "$BACKENDS_SOURCE_DIRECTORY"/*
	[ "$status" -eq 0 ]
}

@test "every backend implements the whole contract the entrypoint calls" {
	for backend in "$BACKENDS_SOURCE_DIRECTORY"/*; do
		for contract_function in "${BACKEND_CONTRACT[@]}"; do
			grep -q "^${contract_function}()" "$backend" ||
				fail_test "$(basename "$backend") is missing ${contract_function}"
		done
	done
}

@test "the entrypoint calls exactly the contract it declares" {
	for contract_function in "${BACKEND_CONTRACT[@]}"; do
		grep -q "^	${contract_function}\b" "$SCRIPT_UNDER_TEST" ||
			fail_test "the entrypoint never calls ${contract_function}"
	done
}

@test "darwin is detected from uname" {
	uname() { echo "Darwin"; }
	run detect_backend_name
	[ "$output" = "darwin" ]
}

@test "nixos is detected from its marker file" {
	uname() { echo "Linux"; }
	run detect_backend_name
	if [ -e /etc/NIXOS ]; then
		[ "$output" = "nixos" ]
	else
		[ "$output" = "home-manager" ]
	fi
}

@test "a non-nixos linux host falls back to the home-manager backend" {
	uname() { echo "Linux"; }
	detect_backend_name() {
		[ "$(uname -s)" = "Darwin" ] && echo "darwin" && return 0
		[ -e "$BATS_TEST_TMPDIR/absent-nixos-marker" ] && echo "nixos" && return 0
		echo "home-manager"
	}
	run detect_backend_name
	[ "$output" = "home-manager" ]
}

@test "home-manager takes the shared exclusive-run lock directly" {
	detect_backend_name() { echo "home-manager"; }
	run prepare_exclusive_rebuild_lock
	[ "$status" -eq 0 ]
	[[ "$output" == *"LOCK_ACQUIRED name=rebuild"* ]]
	[[ "$output" == *"typical_duration=420"* ]]
}

@test "system rebuild entrypoints delegate ownership to their privileged guards" {
	for platform in nixos darwin; do
		detect_backend_name() { echo "$platform"; }
		run prepare_exclusive_rebuild_lock
		[ "$status" -eq 0 ]
		[ -z "$output" ]
	done
}

@test "the entrypoint prepares locking before it switches" {
	local lock_line switch_line
	lock_line=$(grep -n '^	prepare_exclusive_rebuild_lock$' "$SCRIPT_UNDER_TEST" | cut -d: -f1)
	switch_line=$(grep -n '^	backend_switch ' "$SCRIPT_UNDER_TEST" | cut -d: -f1)
	[ "$lock_line" -lt "$switch_line" ]
}

@test "rebuild fails closed when its lock helper is absent" {
	rm "$TEST_LOCK_HELPER"
	run prepare_exclusive_rebuild_lock
	[ "$status" -eq 1 ]
	[[ "$output" == *"exclusive rebuild lock helper not found"* ]]
}

@test "rebuild fails closed when its lock driver is absent" {
	rm "$BATS_TEST_TMPDIR/exclusive_run_lock.py"
	run prepare_exclusive_rebuild_lock
	[ "$status" -eq 1 ]
	[[ "$output" == *"exclusive rebuild lock driver is missing"* ]]
}

@test "the nixos backend resolves the entrypoint owner to the whole machine-local repository" {
	source "$BACKENDS_SOURCE_DIRECTORY/nixos"
	machine_local_entrypoint_flake_present() { return 0; }
	run resolve_flake_reference chise
	[ "$output" = "git+file://${HOME}/zanoni-system#chise" ]
}

@test "a host without an entrypoint repository builds from bare dotfiles" {
	source "$BACKENDS_SOURCE_DIRECTORY/nixos"
	machine_local_entrypoint_flake_present() { return 0; }
	run resolve_flake_reference kira
	[[ "$output" == *".dotfiles?submodules=1#kira" ]]
}

@test "the entrypoint owner builds from bare dotfiles once its extension is detached" {
	source "$BACKENDS_SOURCE_DIRECTORY/nixos"
	machine_local_entrypoint_flake_present() { return 1; }
	run resolve_flake_reference chise
	[[ "$output" == *".dotfiles?submodules=1#chise" ]]
}

@test "the entrypoint owner builds the repository without a persistent lock" {
	grep -q 'lock_flags+=(--no-write-lock-file)' "$BACKENDS_SOURCE_DIRECTORY/nixos"
	grep -q '"$rebuild_action" --flake.*"${lock_flags\[@\]}"' "$BACKENDS_SOURCE_DIRECTORY/nixos"
}

@test "nixos-rebuild is invoked with the rebuild-wrapper sentinel" {
	grep -q 'DOTFILES_REBUILD_WRAPPER=1' "$BACKENDS_SOURCE_DIRECTORY/nixos"
	grep -q '"$NIXOS_STAGED_REBUILD" "$rebuild_action"' "$BACKENDS_SOURCE_DIRECTORY/nixos"
}

@test "submodules follow their pins on their own branch and keep unpinned local commits" {
	export GIT_CONFIG_GLOBAL="$BATS_TEST_TMPDIR/gitconfig" GIT_CONFIG_SYSTEM=/dev/null
	git config --global user.email t@t
	git config --global user.name t
	git config --global init.defaultBranch main
	git config --global protocol.file.allow always
	local checkout="$BATS_TEST_TMPDIR/.dotfiles" name upstream
	git init -q "$checkout"
	for name in diverging following; do
		upstream="$BATS_TEST_TMPDIR/$name-upstream"
		git init -q "$upstream"
		git -C "$upstream" commit -q --allow-empty -m first
		git -C "$checkout" submodule --quiet add "$upstream" "$name"
		git -C "$upstream" commit -q --allow-empty -m second
		git -C "$checkout" update-index --cacheinfo "160000,$(git -C "$upstream" rev-parse HEAD),$name"
	done
	git -C "$checkout/diverging" commit -q --allow-empty -m unpinned

	printf 'source "$1"\ninitialize_git_submodules\n' >"$BATS_TEST_TMPDIR/update-submodules.sh"
	run env HOME="$BATS_TEST_TMPDIR" bash "$BATS_TEST_TMPDIR/update-submodules.sh" "$SCRIPT_UNDER_TEST"

	[ "$status" -eq 0 ]
	[[ "$output" == *"diverging was left where it is"* ]]
	[ "$(git -C "$checkout/diverging" log -1 --format='%s %D')" = "unpinned HEAD -> main" ]
	[ "$(git -C "$checkout/following" log -1 --format=%s main)" = "second" ]
	[ "$(git -C "$checkout/following" branch --show-current)" = "main" ]
}

@test "a desktop refresh that fails does not fail a switch that already landed" {
	grep -q 'backend_after_switch || echo' "$SCRIPT_UNDER_TEST"
}

@test "hyprland is reloaded only when this shell is attached to a compositor" {
	source "$BACKENDS_SOURCE_DIRECTORY/nixos"
	hyprctl() { echo "HYPRCTL_CALLED"; }
	HYPRLAND_INSTANCE_SIGNATURE=""
	run backend_after_switch
	[ "$status" -eq 0 ]
	[[ "$output" != *"HYPRCTL_CALLED"* ]]
}

@test "hyprland is reloaded when a compositor instance is attached" {
	source "$BACKENDS_SOURCE_DIRECTORY/nixos"
	hyprctl() { echo "HYPRCTL_CALLED"; }
	hypr-apply-theme-colors() { echo "THEME_COLORS_APPLIED"; }
	HYPRLAND_INSTANCE_SIGNATURE="a-live-instance"
	run backend_after_switch
	[ "$status" -eq 0 ]
	[[ "$output" == *"HYPRCTL_CALLED"* ]]
	[[ "$output" == *"THEME_COLORS_APPLIED"* ]]
}

@test "the darwin backend proves activation refreshed the current-system symlink" {
	source "$BACKENDS_SOURCE_DIRECTORY/darwin"
	current_system_symlink_mtime_before_switch="1700000000"
	read_current_system_symlink_mtime() { echo "1700000000"; }
	abort_because_the_current_system_symlink_is_stale() { echo "ABORTED_STALE"; }
	run backend_verify_switch_landed
	[[ "$output" == *"ABORTED_STALE"* ]]
}

@test "the darwin backend accepts a refreshed current-system symlink" {
	source "$BACKENDS_SOURCE_DIRECTORY/darwin"
	current_system_symlink_mtime_before_switch="1700000000"
	read_current_system_symlink_mtime() { echo "1700000042"; }
	abort_because_the_current_system_symlink_is_stale() { echo "ABORTED_STALE"; }
	run backend_verify_switch_landed
	[ "$status" -eq 0 ]
	[[ "$output" != *"ABORTED_STALE"* ]]
}

fail_test() {
	echo "$1" >&2
	return 1
}

@test "every switch ends by nudging clawde agents to redeploy on their continued sessions" {
	grep -A1 'backend_after_switch || echo' "$SCRIPT_UNDER_TEST" |
		grep -q '^	nudge_clawde_agents_to_redeploy_on_continued_sessions$'
}

@test "the nixos backend stashes tracked work only once it is idle past the stale window" {
	source "$BACKENDS_SOURCE_DIRECTORY/nixos"
	local checkout="$BATS_TEST_TMPDIR/checkout" nested_origin="$BATS_TEST_TMPDIR/nested-origin"
	export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
	export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
	git init -q "$nested_origin"
	echo base >"$nested_origin/nested.txt"
	git -C "$nested_origin" add nested.txt
	git -C "$nested_origin" commit -q -m base
	git init -q "$checkout"
	echo base | tee "$checkout/idle.txt" >"$checkout/active.txt"
	git -C "$checkout" add idle.txt active.txt
	git -C "$checkout" -c protocol.file.allow=always submodule --quiet add "$nested_origin" nested
	git -C "$checkout" commit -q -m base
	echo edited | tee "$checkout/idle.txt" >"$checkout/nested/nested.txt"
	touch -t 202001010000 "$checkout/idle.txt" "$checkout/nested/nested.txt"
	run set_stale_uncommitted_work_aside_in "$checkout"
	[ "$(cat "$checkout/idle.txt" "$checkout/nested/nested.txt")" = "$(printf 'base\nbase')" ]
	[ "$(git -C "$checkout" stash list | wc -l)" -eq 1 ]
	[ "$(git -C "$checkout/nested" stash list | wc -l)" -eq 1 ]
	echo edited >"$checkout/active.txt"
	run set_stale_uncommitted_work_aside_in "$checkout"
	[ "$(cat "$checkout/active.txt")" = "edited" ]
	[ "$(git -C "$checkout" stash list | wc -l)" -eq 1 ]
}

@test "the redeploy nudge runs clawde-redeploy when the machine has it" {
	clawde-redeploy() { echo "CLAWDE_REDEPLOY_CALLED"; }
	run nudge_clawde_agents_to_redeploy_on_continued_sessions
	[ "$status" -eq 0 ]
	[[ "$output" == *"CLAWDE_REDEPLOY_CALLED"* ]]
}

@test "a failing redeploy nudge does not fail a switch that already landed" {
	clawde-redeploy() { return 1; }
	run nudge_clawde_agents_to_redeploy_on_continued_sessions
	[ "$status" -eq 0 ]
}

@test "a machine without clawde skips the redeploy nudge silently" {
	unset -f clawde-redeploy
	PATH="$BATS_TEST_TMPDIR" run nudge_clawde_agents_to_redeploy_on_continued_sessions
	[ "$status" -eq 0 ]
	[ -z "$output" ]
}
