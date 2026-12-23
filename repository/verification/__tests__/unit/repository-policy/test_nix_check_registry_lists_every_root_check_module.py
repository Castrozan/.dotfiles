import pathlib
import sys

VERIFICATION_DIRECTORY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(VERIFICATION_DIRECTORY))

from helpers.git_inventory import tracked_public_paths  # noqa: E402

REPO_ROOT = VERIFICATION_DIRECTORY.parents[1]


def tracked_repository_paths():
    return tracked_public_paths(REPO_ROOT)


def every_check_module_path():
    return {
        path
        for path in tracked_repository_paths()
        if "/__tests__/" in path and path.endswith("checks.nix")
    }


def check_module_paths_imported_by_another_module(check_module_paths):
    imported_paths = set()
    for tracked_path in tracked_repository_paths():
        if not tracked_path.endswith(".nix"):
            continue
        if tracked_path == "repository/verification/nix-checks/default.nix":
            continue
        source_text = (REPO_ROOT / tracked_path).read_text(encoding="utf-8")
        importing_directory = pathlib.PurePosixPath(tracked_path).parent
        for check_module_path in check_module_paths:
            if check_module_path == tracked_path:
                continue
            relative_path = pathlib.posixpath.relpath(
                check_module_path, str(importing_directory)
            )
            if relative_path in source_text or f"./{relative_path}" in source_text:
                imported_paths.add(check_module_path)
    return imported_paths


def automatically_discoverable_check_module_paths():
    return {
        path
        for path in every_check_module_path()
        if pathlib.PurePosixPath(path).name == "checks.nix"
        and pathlib.PurePosixPath(path).parent.name == "__tests__"
    }


def test_every_root_check_module_uses_the_auto_discovered_file_name():
    check_module_paths = every_check_module_path()
    root_check_module_paths = check_module_paths - (
        check_module_paths_imported_by_another_module(check_module_paths)
    )
    undiscoverable_root_modules = (
        root_check_module_paths - automatically_discoverable_check_module_paths()
    )
    assert not undiscoverable_root_modules, (
        "these check files sit on disk with live assertions that no module imports "
        "and their names prevent the registry from discovering them, so nix flake "
        "check never evaluates them and the module reads as covered while its "
        f"configuration drifts freely; rename each to checks.nix: {sorted(undiscoverable_root_modules)}"
    )
