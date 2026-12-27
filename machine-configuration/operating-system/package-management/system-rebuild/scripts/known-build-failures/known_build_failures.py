from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

BUILD_PLAN_TIMEOUT_SECONDS = 600
STORE_QUERY_TIMEOUT_SECONDS = 60
PLANNED_DERIVATION = re.compile(r"^\s+(/nix/store/\S+\.drv)$", re.MULTILINE)
FAILED_BUILDER = re.compile(
    r"Cannot build '(/nix/store/[^']+\.drv)'\.\s+Reason: builder failed with exit code"
)
EXHAUSTED_MACHINE_MESSAGES = ("No space left on device", "signal: 9", "Killed")


def planned_derivations(system_derivation: str) -> list[str]:
    plan = subprocess.run(
        ["nix-store", "--realise", "--dry-run", system_derivation],
        capture_output=True,
        text=True,
        check=True,
        timeout=BUILD_PLAN_TIMEOUT_SECONDS,
    )
    return PLANNED_DERIVATION.findall(plan.stderr)


def is_download(derivation: str) -> bool:
    query = subprocess.run(
        ["nix-store", "--query", "--binding", "outputHash", derivation],
        capture_output=True,
        text=True,
        check=False,
        timeout=STORE_QUERY_TIMEOUT_SECONDS,
    )
    return query.returncode == 0 and bool(query.stdout.strip())


def failure_marker(memory: Path, derivation: str) -> Path:
    return memory / Path(derivation).name


def refuse(memory: Path, known_failures: list[str]) -> None:
    for derivation in known_failures:
        marker = failure_marker(memory, derivation)
        failed_at = time.strftime(
            "%Y-%m-%d %H:%M:%S", time.localtime(marker.stat().st_mtime)
        )
        print(
            f"error: not building {derivation}: it already failed at {failed_at}"
            " and has not changed since.\n"
            f"  why it failed:    nix log {derivation}\n"
            f"  try it anyway:    sudo rm {marker}",
            file=sys.stderr,
        )


def run_showing_errors(command: list[str]) -> tuple[int, str]:
    error_lines = []
    with subprocess.Popen(
        command, stderr=subprocess.PIPE, text=True, errors="replace"
    ) as build:
        for line in build.stderr:
            sys.stderr.write(line)
            sys.stderr.flush()
            error_lines.append(line)
    return build.returncode, "".join(error_lines)


def remember(memory: Path, errors: str) -> None:
    if any(message in errors for message in EXHAUSTED_MACHINE_MESSAGES):
        return
    for derivation in set(FAILED_BUILDER.findall(errors)):
        if not is_download(derivation):
            memory.mkdir(parents=True, exist_ok=True)
            failure_marker(memory, derivation).touch()


def forget_all(memory: Path) -> None:
    for marker in memory.glob("*.drv"):
        marker.unlink()


def main(arguments: list[str]) -> int:
    memory = Path(arguments[0])
    system_derivation = arguments[1]
    build_command = arguments[2:]
    known_failures = [
        derivation
        for derivation in (
            planned_derivations(system_derivation) if any(memory.glob("*.drv")) else []
        )
        if failure_marker(memory, derivation).exists()
    ]
    if known_failures:
        refuse(memory, known_failures)
        return 1
    exit_status, errors = run_showing_errors(build_command)
    if exit_status == 0:
        forget_all(memory)
    else:
        remember(memory, errors)
    return exit_status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
