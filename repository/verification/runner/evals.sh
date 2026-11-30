#!/usr/bin/env bash

readonly TIER_SKIPPED_STATUS=77
readonly TIER_EVALUATION_REPORTS_DIRECTORY="${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles-test-tier-evaluations"

_run_agent_evals() {
	local tier_title=$1
	local tier_name=$2
	shift 2

	if ! command -v dotfiles-evals &>/dev/null; then
		echo "SKIP: dotfiles-evals not installed, skipping $tier_title" >&2
		return $TIER_SKIPPED_STATUS
	fi

	local tier_report_path="$TIER_EVALUATION_REPORTS_DIRECTORY/$tier_name/relatorio.html"
	local evaluation_status=0
	local worktree_list main_worktree
	worktree_list=$(git -C "$REPO_DIR" worktree list --porcelain) || return 1
	main_worktree=${worktree_list%%$'\n'*}
	main_worktree=${main_worktree#worktree }
	if [[ -z "$main_worktree" ]]; then
		echo "Cannot locate the main worktree for agent evals" >&2
		return 1
	fi
	# agent-evals creates its detached worktree under Node's temporary directory.
	local eval_tmpdir="$main_worktree/.worktrees"
	mkdir -p "$eval_tmpdir" || return 1
	echo "--- $tier_title ---"
	echo "report: $tier_report_path"
	(cd "$REPO_DIR" && TMPDIR="$eval_tmpdir" dotfiles-evals run --relatorio "$tier_report_path" "$@") || evaluation_status=$?
	echo ""
	return "$evaluation_status"
}

_run_agent_evals_in_session_sandbox() {
	local tier_title=$1

	if ! command -v bwrap &>/dev/null; then
		echo "SKIP: bwrap not installed (the agent-evals session sandbox is Linux-only), skipping $tier_title" >&2
		return $TIER_SKIPPED_STATUS
	fi

	_run_agent_evals "$@"
}

_run_evals_tier() {
	_run_agent_evals "Agent Evals (LLM)" evals
}

_run_integration_tier() {
	_run_agent_evals_in_session_sandbox "Integration Workflow Evals (real agent sessions)" integration --categoria integration_workflows
}

_run_e2e_tier() {
	_run_agent_evals_in_session_sandbox "End-to-end Workflow Evals (real agent sessions)" e2e --categoria end_to_end_workflows
}
