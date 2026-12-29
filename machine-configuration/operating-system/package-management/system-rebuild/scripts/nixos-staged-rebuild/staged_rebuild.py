import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from derivation_file_cache import derivation_files_kept_in_memory
from normal_priority_daemon import normal_priority_daemon
from parallel_evaluator import evaluator_command
from staged_command import command_failure_status, run_command
from staged_native import native_profile_path, parse_native_options
from staged_orphans import (
    STAGING_DIRECTORY_PREFIX,
    remove_orphaned_staging_directories,
)
from memory_components import measure_components
from memory_records import append_record
from staged_sources import (
    read_prepared_request,
    retain_source_roots,
    validate_store_path,
)

PARALLEL_SMALL_DERIVATION_BUILDS = "6"
PARALLEL_PACKAGE_BUILDS = "3"
COMPILE_AHEAD_OF_PACKAGES = ["nice", "-n", "10", "ionice", "-c", "2", "-n", "7"]
COMPILE_BEHIND_EVERYTHING = ["nice", "-n", "19", "ionice", "-c", "3"]


def run_staged_rebuild(action, request_path, temporary):
    arguments, sources = read_prepared_request(request_path, action)
    options = parse_native_options(arguments)
    source_reference = options.flake_reference.split("#", 1)[0]
    if not source_reference.startswith("path:"):
        raise ValueError("privileged evaluation requires an immutable prefetched flake")
    validate_store_path(source_reference.removeprefix("path:"))
    retain_source_roots(sources, temporary, "source_retention")
    record_rebuild_context(request_path, options)
    with derivation_files_kept_in_memory():
        with normal_priority_daemon(temporary) as store:
            derivation = run_command(
                "evaluation",
                [
                    *evaluator_command(store),
                    "--extra-experimental-features",
                    "nix-command flakes",
                    "eval",
                    "--raw",
                    *options.evaluation_flags,
                    "--offline",
                    "--option",
                    "substitute",
                    "true",
                    "--no-write-lock-file",
                    options.derivation_attribute,
                ],
                True,
            )
        validate_store_path(derivation)
        if not derivation.endswith(".drv"):
            raise ValueError("evaluation did not return a system derivation")
        cache_verdict = run_command(
            "cache_lookup", [os.environ["LOOK_UP_MISSING_OUTPUTS"], derivation], True
        )
    packages_root = os.environ.get("REBUILD_PACKAGES_ROOT")
    realization_root = Path(packages_root or Path(temporary) / "system")
    retain_result = ["--add-root", realization_root, "--indirect"]
    if cache_verdict == "already-built":
        [built_system] = run_command(
            "built_system", ["nix-store", "--query", "--outputs", derivation], True
        ).splitlines()
        run_command(
            "realization",
            [
                "nix-store",
                "--realise",
                validate_store_path(built_system),
                *retain_result,
            ],
        )
    else:
        build_system(derivation, cache_verdict, options, retain_result)
    if not realization_root.is_symlink():
        raise ValueError("realization did not create its system GC root")
    if packages_root:
        return
    system_path = validate_store_path(str(realization_root.resolve()))
    run_command(
        "activation",
        [
            "env",
            f"NIXOS_INSTALL_BOOTLOADER={int(options.install_bootloader)}",
            os.environ["ROLLBACK_ACTIVATION"],
            options.action,
            native_profile_path(options.profile_name),
            system_path,
        ],
    )
    start_background_garbage_collection()


def build_system(derivation, cache_verdict, options, retain_result):
    download_flags = (
        ["--option", "substitute", "false"]
        if cache_verdict == "nothing-to-download"
        else []
    )
    is_package_build = bool(os.environ.get("REBUILD_PACKAGES_ROOT"))
    run_command(
        "realization",
        [
            *(
                COMPILE_BEHIND_EVERYTHING
                if is_package_build
                else COMPILE_AHEAD_OF_PACKAGES
            ),
            os.environ["REFUSE_KNOWN_BUILD_FAILURES"],
            derivation,
            "nix-store",
            "--realise",
            derivation,
            "--max-jobs",
            PARALLEL_PACKAGE_BUILDS
            if is_package_build
            else PARALLEL_SMALL_DERIVATION_BUILDS,
            *options.realization_flags,
            *download_flags,
            *retain_result,
        ],
    )


def start_background_garbage_collection():
    try:
        subprocess.run(
            [
                "systemctl",
                "start",
                "--no-block",
                "nix-free-space-garbage-collection.service",
            ],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return


def record_rebuild_context(request_path, options):
    request = json.loads(Path(request_path).read_text())
    public_reference = request.get("public_reference")
    append_record(
        {
            "sources": {
                "configuration": options.flake_reference,
                "public": public_reference,
            }
        }
    )
    if os.environ.get("REBUILD_MEASURE_MEMORY") == "1":
        if not isinstance(public_reference, str):
            raise ValueError("component measurements require the pinned public source")
        public_path = validate_store_path(request["public_path"])
        if public_path not in request["sources"]:
            raise ValueError("component measurement source was not prefetched")
        measure_components(
            "path:" + public_path,
            options.configuration_attribute,
            os.environ["REBUILD_MEMORY_SYSTEM"],
            options.evaluation_flags,
        )


def main():
    try:
        remove_orphaned_staging_directories()
        with tempfile.TemporaryDirectory(
            prefix=f"{STAGING_DIRECTORY_PREFIX}{os.getpid()}-"
        ) as temporary:
            run_staged_rebuild(sys.argv[1], sys.argv[2], temporary)
        return 0
    except subprocess.CalledProcessError as error:
        return command_failure_status(error)
    except (OSError, ValueError, KeyError) as error:
        print(f"error: staged rebuild failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
