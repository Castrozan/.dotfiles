#!/usr/bin/env bats

setup() {
	sandbox="$(cd "$(mktemp -d)" && pwd -P)"
	hooks_directory="$sandbox/hooks"
	repository="$sandbox/repository"
	mkdir -p "$hooks_directory"
	cp "$DOTFILES_ROOT_DIRECTORY/repository/git-hooks/keep-worktree-inside-repository.sh" \
		"$hooks_directory/post-checkout"
	chmod +x "$hooks_directory/post-checkout"
	export GIT_CONFIG_GLOBAL="$sandbox/gitconfig"
	export GIT_CONFIG_SYSTEM=/dev/null
	git config --global core.hooksPath "$hooks_directory"
	git config --global user.email test@example.com
	git config --global user.name test
	git config --global init.defaultBranch main
	git init -q "$repository"
	git -C "$repository" commit -q --allow-empty -m "chore: init"
	git -C "$repository" branch topic
}

teardown() {
	rm -rf "$sandbox"
}

registered_worktree_count() {
	git -C "$repository" worktree list --porcelain | grep -c '^worktree '
}

@test "a worktree beside the repository is refused and removed" {
	run git -C "$repository" worktree add -q ../stray topic
	[ "$status" -ne 0 ]
	[[ "$output" == *"outside its repository"* ]]
	[ ! -e "$sandbox/stray" ]
	[ "$(registered_worktree_count)" -eq 1 ]
}

@test "a worktree at an absolute path outside the repository is refused and removed" {
	run git -C "$repository" worktree add -q "$sandbox/elsewhere/stray" topic
	[ "$status" -ne 0 ]
	[ ! -e "$sandbox/elsewhere/stray" ]
	[ "$(registered_worktree_count)" -eq 1 ]
}

@test "a worktree directly in the repository root is refused and removed" {
	run git -C "$repository" worktree add -q stray topic
	[ "$status" -ne 0 ]
	[ ! -e "$repository/stray" ]
}

@test "a worktree created from inside another worktree is judged against the main repository" {
	git -C "$repository" worktree add -q .worktrees/first topic
	run git -C "$repository/.worktrees/first" worktree add -q -b nested .worktrees/nested
	[ "$status" -ne 0 ]
	[ ! -e "$repository/.worktrees/first/.worktrees/nested" ]
	run git -C "$repository/.worktrees/first" worktree add -q "$repository/.worktrees/second" nested
	[ "$status" -eq 0 ]
	[ -d "$repository/.worktrees/second" ]
}

@test "a worktree under the repository worktrees directory is kept" {
	run git -C "$repository" worktree add -q .worktrees/topic topic
	[ "$status" -eq 0 ]
	[ -d "$repository/.worktrees/topic" ]
}

@test "a worktree under the built-in claude worktrees directory is kept" {
	run git -C "$repository" worktree add -q .claude/worktrees/topic topic
	[ "$status" -eq 0 ]
	[ -d "$repository/.claude/worktrees/topic" ]
}

@test "the sanctioned override keeps a worktree outside the repository" {
	WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1 run git -C "$repository" worktree add -q ../sanctioned topic
	[ "$status" -eq 0 ]
	[ -d "$sandbox/sanctioned" ]
}

@test "an outside worktree that holds work is refused but never deleted" {
	WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1 git -C "$repository" worktree add -q --orphan -b unborn ../holding
	printf 'unsaved\n' >"$sandbox/holding/notes.txt"
	run git -C "$sandbox/holding" checkout -q topic
	[ "$status" -ne 0 ]
	[[ "$output" == *"left in place"* ]]
	[ -f "$sandbox/holding/notes.txt" ]
}

@test "switching branches and cloning are untouched" {
	run git -C "$repository" checkout -q topic
	[ "$status" -eq 0 ]
	run git clone -q "$repository" "$sandbox/clone"
	[ "$status" -eq 0 ]
	[ -d "$sandbox/clone/.git" ]
}
