import os
import pathlib
import platform
import shutil
import subprocess

HARNESS_TESTS_ROOT = pathlib.Path(__file__).resolve().parents[3]
RUNNER_DIRECTORY = HARNESS_TESTS_ROOT / "runner"

UNIT_TIER_TEST_PATTERN = "*/__tests__/unit/test_*.py"

LINUX_ONLY_CAPABILITY = "machine-configuration/linux_only_capability"
DARWIN_ONLY_CAPABILITY = "machine-configuration/darwin_only_capability"
SHARED_CAPABILITY_MODULE = "machine-configuration/included_capability"
AGENT_HARNESS_MODULE = "agent-harness/included_harness"
PRUNED_MODULES = (
    "private-configuration/pruned_submodule",
    ".worktrees/pruned_worktree",
)

FOREIGN_PLATFORM_CAPABILITY = (
    LINUX_ONLY_CAPABILITY if platform.system() == "Darwin" else DARWIN_ONLY_CAPABILITY
)
LOCAL_PLATFORM_CAPABILITY = (
    DARWIN_ONLY_CAPABILITY if platform.system() == "Darwin" else LINUX_ONLY_CAPABILITY
)

PLANTED_TEST_MODULE_DIRECTORIES = (
    AGENT_HARNESS_MODULE,
    LINUX_ONLY_CAPABILITY,
    DARWIN_ONLY_CAPABILITY,
    SHARED_CAPABILITY_MODULE,
    *PRUNED_MODULES,
)


def _plant_unit_test_under_each_module(fake_repository_root):
    for module_directory in PLANTED_TEST_MODULE_DIRECTORIES:
        unit_directory = fake_repository_root / module_directory / "__tests__" / "unit"
        unit_directory.mkdir(parents=True)
        (unit_directory / "test_planted.py").write_text(
            "def test_planted():\n    assert True\n"
        )


def _relative_planted_test(module_directory):
    return f"{module_directory}/__tests__/unit/test_planted.py"


def _discover_with_policy(fake_repository_root, discovery_policy):
    runner_directory = fake_repository_root / "runner"
    runner_directory.mkdir()
    discovery_library = runner_directory / "discovery.sh"
    shutil.copyfile(RUNNER_DIRECTORY / discovery_library.name, discovery_library)
    platform_roots_library = "foreign-platform-test-roots.sh"
    shutil.copyfile(
        RUNNER_DIRECTORY / platform_roots_library,
        runner_directory / platform_roots_library,
    )
    (runner_directory / "linux-only-test-roots.txt").write_text(
        f"{LINUX_ONLY_CAPABILITY}\n"
    )
    (runner_directory / "darwin-only-test-roots.txt").write_text(
        f"{DARWIN_ONLY_CAPABILITY}\n"
    )
    bash_executable = shutil.which("bash") or "/bin/bash"
    shell_program = (
        f'source "{discovery_library}"\n'
        f'_discover_test_files "{discovery_policy}" "{UNIT_TIER_TEST_PATTERN}"\n'
    )
    completed = subprocess.run(
        [bash_executable, "-c", shell_program],
        env={"PATH": os.environ.get("PATH", ""), "REPO_DIR": str(fake_repository_root)},
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, (
        f"discovery returned {completed.returncode}\nstderr: {completed.stderr}"
    )
    discovered_relative_paths = set()
    for absolute_path_line in completed.stdout.splitlines():
        if absolute_path_line:
            discovered_relative_paths.add(
                str(pathlib.Path(absolute_path_line).relative_to(fake_repository_root))
            )
    return discovered_relative_paths


def test_platform_scoped_discovery_excludes_foreign_platform_and_pruned_dirs(tmp_path):
    fake_repository_root = tmp_path / "repo"
    _plant_unit_test_under_each_module(fake_repository_root)

    discovered = _discover_with_policy(fake_repository_root, "platform-scoped")

    assert _relative_planted_test(AGENT_HARNESS_MODULE) in discovered
    assert _relative_planted_test(SHARED_CAPABILITY_MODULE) in discovered
    assert _relative_planted_test(LOCAL_PLATFORM_CAPABILITY) in discovered
    assert _relative_planted_test(FOREIGN_PLATFORM_CAPABILITY) not in discovered
    for pruned_module in PRUNED_MODULES:
        assert _relative_planted_test(pruned_module) not in discovered


def test_cross_platform_discovery_includes_both_platforms_but_prunes_vendored(tmp_path):
    fake_repository_root = tmp_path / "repo"
    _plant_unit_test_under_each_module(fake_repository_root)

    discovered = _discover_with_policy(fake_repository_root, "cross-platform")

    assert _relative_planted_test(AGENT_HARNESS_MODULE) in discovered
    assert _relative_planted_test(LINUX_ONLY_CAPABILITY) in discovered
    assert _relative_planted_test(DARWIN_ONLY_CAPABILITY) in discovered
    assert _relative_planted_test(SHARED_CAPABILITY_MODULE) in discovered
    for pruned_module in PRUNED_MODULES:
        assert _relative_planted_test(pruned_module) not in discovered
