import os
import pathlib
import shutil
import subprocess

import pytest

HARNESS_TESTS_ROOT = pathlib.Path(__file__).resolve().parents[3]
DISCOVERY_LIBRARY = HARNESS_TESTS_ROOT / "runner" / "discovery.sh"
PYTEST_TIER_LIBRARY = HARNESS_TESTS_ROOT / "runner" / "pytest.sh"
LINE_COUNT_TIER_LIBRARY = HARNESS_TESTS_ROOT / "runner" / "line-counts.sh"

MODERN_BASH_CANDIDATE_PATHS = (
    "/run/current-system/sw/bin/bash",
    f"/etc/profiles/per-user/{os.environ.get('USER', '')}/bin/bash",
    "/opt/homebrew/bin/bash",
)


def resolve_modern_bash_absolute_path() -> str:
    candidates = [shutil.which("bash"), *MODERN_BASH_CANDIDATE_PATHS]
    for candidate in candidates:
        if not candidate or not os.path.exists(candidate):
            continue
        probe = subprocess.run(
            [candidate, "-c", "echo ${BASH_VERSINFO[0]}"],
            capture_output=True,
            text=True,
        )
        if probe.stdout.strip().isdigit() and int(probe.stdout.strip()) >= 4:
            return candidate
    pytest.skip("no bash >= 4 available to exercise the tier libraries")


def build_repo_with_one_failing_unit_test(repo_root: pathlib.Path) -> None:
    tier_directory = repo_root / "home" / "base" / "mod" / "__tests__" / "unit"
    tier_directory.mkdir(parents=True)
    (tier_directory / "test_failing.py").write_text(
        "def test_that_fails():\n    assert False\n"
    )


def run_pytest_tier_without_errexit(repo_root: pathlib.Path):
    return subprocess.run(
        [
            resolve_modern_bash_absolute_path(),
            "-c",
            f"source {DISCOVERY_LIBRARY}\n"
            f"source {PYTEST_TIER_LIBRARY}\n"
            "_run_pytest_tier unit quick\n",
        ],
        env={"PATH": os.environ["PATH"], "REPO_DIR": str(repo_root)},
        capture_output=True,
        text=True,
    )


def test_the_pytest_tier_propagates_status_without_relying_on_errexit(tmp_path):
    if shutil.which("pytest") is None:
        pytest.skip("pytest unavailable")
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    build_repo_with_one_failing_unit_test(repo_root)
    test_file = repo_root / "home/base/mod/__tests__/unit/test_failing.py"

    for assertion, expected_success in (("False", False), ("True", True)):
        test_file.write_text(f"def test_example():\n    assert {assertion}\n")
        completed = run_pytest_tier_without_errexit(repo_root)
        assert (completed.returncode == 0) == expected_success, (
            f"stdout: {completed.stdout}\nstderr: {completed.stderr}"
        )


def run_line_count_check_without_errexit(script_directory: pathlib.Path):
    return subprocess.run(
        [
            resolve_modern_bash_absolute_path(),
            "-c",
            f"SCRIPT_DIR={script_directory}\n"
            f"source {LINE_COUNT_TIER_LIBRARY}\n"
            "_run_line_count_check\n",
        ],
        capture_output=True,
        text=True,
    )


def test_the_line_count_check_propagates_status_without_relying_on_errexit(tmp_path):
    if shutil.which("python3") is None:
        pytest.skip("python3 unavailable")
    for status in (0, 1):
        (tmp_path / "check-line-counts.py").write_text(f"raise SystemExit({status})\n")
        completed = run_line_count_check_without_errexit(tmp_path)
        assert completed.returncode == status, (
            f"stdout: {completed.stdout}\nstderr: {completed.stderr}"
        )
