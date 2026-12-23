#!/usr/bin/env sh

previous_head="$1"

case "$previous_head" in
*[!0]*) exit 0 ;;
esac

[ "${WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED:-}" = 1 ] && exit 0

git_directory=$(git rev-parse --path-format=absolute --git-dir) || exit 0
common_directory=$(git rev-parse --path-format=absolute --git-common-dir) || exit 0
[ "$git_directory" = "$common_directory" ] && exit 0

created_worktree=$(git rev-parse --show-toplevel) || exit 0
main_worktree=$(env -u GIT_DIR -u GIT_WORK_TREE git -C "$common_directory" rev-parse --show-toplevel 2>/dev/null) ||
	main_worktree=$(git worktree list --porcelain | sed -n '1s/^worktree //p')
[ -z "$main_worktree" ] && exit 0

enclosing_worktree=$(git -C "$(dirname "$created_worktree")" rev-parse --show-toplevel 2>/dev/null)

case "$created_worktree" in
"$main_worktree"/.worktrees/* | "$main_worktree"/.claude/worktrees/*)
	[ -z "$enclosing_worktree" ] && exit 0
	[ "$enclosing_worktree" = "$main_worktree" ] && exit 0
	;;
esac

printf 'post-checkout: worktree %s is outside its repository.\n' "$created_worktree" >&2
printf 'Worktrees live under %s/.worktrees/<name>.\n' "$main_worktree" >&2

unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
if git -C "$main_worktree" worktree remove "$created_worktree" 2>/dev/null; then
	printf 'It was removed; any branch it created remains. Recreate it with:\n' >&2
	printf '  git worktree add .worktrees/<name> <branch>\n' >&2
else
	printf 'It holds work, so it was left in place. Relocate it with:\n' >&2
	printf '  git worktree move %s %s/.worktrees/<name>\n' "$created_worktree" "$main_worktree" >&2
fi
printf 'A sanctioned exception sets WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1.\n' >&2
exit 1
