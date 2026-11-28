import os
from pathlib import Path
import subprocess
import tempfile
import time

from swift_coverage_report import cobertura_coverage_xml
from swift_junit_report import SwiftSuiteOutcome, swift_junit_xml


REPOSITORY = Path(__file__).resolve().parents[3]
DESKTOP = Path("machine-configuration/desktop")
SWITCHER = DESKTOP / "window-management/workspace-window-switcher"
SWITCHER_TESTS = "swift-sources/__tests__"


def compile_test_binary(source_directories, entry_point, test_sources, binary):
    production_sources = sorted(
        path
        for source_directory in source_directories
        for path in (REPOSITORY / source_directory).rglob("*.swift")
        if path.name not in {entry_point, "Package.swift"}
        and "__tests__" not in path.parts
    )
    subprocess.run(
        [
            "xcrun",
            "swiftc",
            "-profile-generate",
            "-profile-coverage-mapping",
            "-o",
            str(binary),
            *map(str, production_sources),
            *map(str, test_sources),
        ],
        check=True,
        timeout=180,
    )


def _compile_switcher_suite(binary):
    test_sources = sorted((REPOSITORY / SWITCHER / SWITCHER_TESTS).rglob("*.swift"))
    if not test_sources:
        raise ValueError(f"No Swift tests found: {SWITCHER / SWITCHER_TESTS}")
    compile_test_binary(
        [SWITCHER / "swift-sources", DESKTOP / "input/command-sockets/swift-sources"],
        "main.swift",
        test_sources,
        binary,
    )


def _run_switcher_suite(binary, environment):
    started = time.monotonic()
    failure_message = None
    try:
        subprocess.run([str(binary)], env=environment, check=True, timeout=30)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        failure_message = str(error)
    return SwiftSuiteOutcome(
        f"{SWITCHER.name} {SWITCHER_TESTS}",
        time.monotonic() - started,
        failure_message,
    )


def _write_junit_report(outcomes):
    report_directory = Path(
        os.environ.get(
            "DOTFILES_TEST_REPORT_DIRECTORY", REPOSITORY / ".quality-results"
        )
    )
    report_directory.mkdir(parents=True, exist_ok=True)
    (report_directory / "swift-junit.xml").write_text(swift_junit_xml(outcomes) + "\n")
    failed = [outcome.name for outcome in outcomes if outcome.failure_message]
    if failed:
        raise SystemExit(f"Swift suites failed: {', '.join(failed)}")


def collect_coverage(output_directory):
    output_directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dotfiles-swift-coverage-") as temporary:
        directory = Path(temporary)
        environment = dict(
            os.environ, LLVM_PROFILE_FILE=str(directory / "%m-%p.profraw")
        )
        binary = directory / "workspace-window-switcher-tests"
        _compile_switcher_suite(binary)
        _write_junit_report([_run_switcher_suite(binary, environment)])
        profile = directory / "coverage.profdata"
        subprocess.run(
            [
                "xcrun",
                "llvm-profdata",
                "merge",
                "-sparse",
                *map(str, directory.glob("*.profraw")),
                "-o",
                str(profile),
            ],
            check=True,
            timeout=60,
        )
        command = [
            "xcrun",
            "llvm-cov",
            "export",
            str(binary),
            f"-instr-profile={profile}",
            "-format=lcov",
        ]
        report = subprocess.run(
            command, check=True, capture_output=True, text=True, timeout=60
        ).stdout
        (output_directory / "swift-coverage.xml").write_text(
            cobertura_coverage_xml(report, REPOSITORY) + "\n"
        )
        subprocess.run(
            [
                "xcrun",
                "llvm-cov",
                "report",
                str(binary),
                f"-instr-profile={profile}",
            ],
            check=True,
            timeout=60,
        )


if __name__ == "__main__":
    collect_coverage(REPOSITORY / ".coverage-reports")
