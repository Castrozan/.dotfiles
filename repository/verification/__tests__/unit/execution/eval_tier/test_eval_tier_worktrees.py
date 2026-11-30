import pathlib
import subprocess

from test_eval_tier_runner import (
    HARNESS_TESTS_ROOT,
    SUBPROCESS_TIMEOUT_SECONDS,
    TIER_FUNCTIONS,
    _run_tier_with_recording_command,
)


def test_tiers_place_temporary_worktrees_inside_the_main_checkout(tmp_path):
    worktrees = subprocess.check_output(
        ["git", "-C", str(HARNESS_TESTS_ROOT), "worktree", "list", "--porcelain"],
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    main = pathlib.Path(worktrees.splitlines()[0].removeprefix("worktree "))
    for tier in TIER_FUNCTIONS:
        tier_path = tmp_path / tier
        tier_path.mkdir()
        completed, _ = _run_tier_with_recording_command(tier, tier_path, 0)
        assert completed.returncode == 0, completed.stderr
        actual = pathlib.Path((tier_path / "bin" / "recorded-tmpdir").read_text())
        assert actual == main / ".worktrees"
