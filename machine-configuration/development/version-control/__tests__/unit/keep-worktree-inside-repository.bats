#!/usr/bin/env bats

load '../../../../../repository/verification/helpers/bash-script-assertions'

setup() {
	SCRIPT_UNDER_TEST="$DOTFILES_ROOT_DIRECTORY/repository/git-hooks/keep-worktree-inside-repository.sh"
	export SCRIPT_UNDER_TEST
	sandbox="$(cd "$(mktemp -d)" && pwd -P)"
	repository="$sandbox/repository"
	mkdir -p "$sandbox/hooks"
	cp "$SCRIPT_UNDER_TEST" "$sandbox/hooks/post-checkout"
	chmod +x "$sandbox/hooks/post-checkout"
	export GIT_CONFIG_GLOBAL="$sandbox/gitconfig"
	export GIT_CONFIG_SYSTEM=/dev/null
	git config --global core.hooksPath "$sandbox/hooks"
	git config --global user.email test@example.com
	git config --global user.name test
	git config --global init.defaultBranch main
	git init -q "$repository"
	git -C "$repository" commit -q --allow-empty -m "chore: init"
	git -C "$repository" worktree add -q --detach .worktrees/linked
}

teardown() {
	rm -rf "$sandbox"
}

@test "a new worktree anywhere but the main repository worktrees directory is refused and removed" {
	while read -r starting_directory destination; do
		run git -C "$sandbox/$starting_directory" worktree add -q --detach "$destination"
		[ "$status" -ne 0 ]
		[[ "$output" == *"outside its repository"* ]]
		[ ! -e "$sandbox/$starting_directory/$destination" ]
		[ "$(git -C "$repository" worktree list --porcelain | grep -c '^worktree ')" -eq 2 ]
	done <<-'MISPLACED_DESTINATIONS'
		repository ../beside
		repository ../elsewhere/deeper
		repository in-the-root
		repository/.worktrees/linked .worktrees/nested
	MISPLACED_DESTINATIONS
}

@test "an outside worktree that holds work is refused but never deleted" {
	WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1 git -C "$repository" worktree add -q --orphan -b unborn ../holding
	printf 'unsaved\n' >"$sandbox/holding/notes.txt"
	git -C "$repository" branch topic
	run git -C "$sandbox/holding" checkout -q topic
	[ "$status" -ne 0 ]
	[[ "$output" == *"left in place"* ]]
	[ -f "$sandbox/holding/notes.txt" ]
}

@test "every checkout that is not a misplaced new worktree succeeds" {
	git -C "$repository" branch topic
	git -C "$repository" worktree add -q --detach .worktrees/kept
	git -C "$repository" worktree add -q --detach .worktrees/grouped/kept
	git -C "$repository" worktree add -q --detach .claude/worktrees/kept
	git -C "$repository/.worktrees/linked" worktree add -q --detach "$repository/.worktrees/from-linked"
	WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1 git -C "$repository" worktree add -q --detach ../sanctioned
	git -C "$repository" checkout -q topic
	git clone -q "$repository" "$sandbox/clone"
	[ "$(git -C "$repository" worktree list --porcelain | grep -c '^worktree ')" -eq 7 ]
	git -C "$repository" -c protocol.file.allow=always submodule --quiet add "$sandbox/clone" nested
	git -C "$repository/nested" worktree add -q --detach .worktrees/kept
	[ -e "$repository/nested/.worktrees/kept/.git" ]
	run git -C "$repository/nested" worktree add -q --detach ../beside-nested
	[ "$status" -ne 0 ]
	[ ! -e "$repository/beside-nested" ]
}
