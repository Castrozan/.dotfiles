from __future__ import annotations

import subprocess
import tempfile
import time
from dataclasses import dataclass

COMMAND_TIMEOUT_SECONDS = 30
SETTLE_TIMEOUT_SECONDS = 15
SETTLE_POLL_INTERVAL_SECONDS = 0.25
TIMEOUT_EXIT_CODE = 124


@dataclass(frozen=True)
class ShellResult:
    exit_code: int
    error_output: str


def run_shell(command: str) -> ShellResult:
    with tempfile.TemporaryFile(mode="w+") as error_capture:
        try:
            completed = subprocess.run(
                ["bash", "-c", command],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=error_capture,
                timeout=COMMAND_TIMEOUT_SECONDS,
                start_new_session=True,
            )
            exit_code = completed.returncode
        except subprocess.TimeoutExpired:
            exit_code = TIMEOUT_EXIT_CODE
            error_capture.write(f"timed out after {COMMAND_TIMEOUT_SECONDS}s")
        error_capture.seek(0)
        return ShellResult(
            exit_code=exit_code, error_output=error_capture.read().strip()
        )


def check_holds(command: str) -> bool:
    return run_shell(command).exit_code == 0


def wait_until_check_reads(command: str, expected: bool) -> bool:
    deadline = time.monotonic() + SETTLE_TIMEOUT_SECONDS
    while True:
        if check_holds(command) == expected:
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(SETTLE_POLL_INTERVAL_SECONDS)


def transition(
    action_command: str, check_command: str, expected: bool, action: str
) -> str | None:
    result = run_shell(action_command)
    if result.exit_code != 0:
        error_summary = (
            result.error_output.splitlines()[-1]
            if result.error_output
            else "no error output"
        )
        return f"{action} exited {result.exit_code} ({error_summary}); command: {action_command}"
    if not wait_until_check_reads(check_command, expected):
        expected_word = "true" if expected else "false"
        return (
            f"{action} returned 0 but the check did not read {expected_word} within "
            f"{SETTLE_TIMEOUT_SECONDS}s; check: {check_command}"
        )
    return None
