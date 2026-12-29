from __future__ import annotations

import getpass
import os
import re
import shutil
import subprocess
from pathlib import Path

CALLER_VARIABLES = ("CLAUDE_CODE_SESSION_ID", "REX_BLOCK", "HERDR_PANE_ID")
WATCHING_PREFIX = "watching:"
EVERY_OUTCOME_PREFIX = "every-outcome:"
DELIVERY_TIMEOUT_SECONDS = 30
QUOTED_ERROR_LINES = 6
QUOTED_LINE_CHARACTERS = 200
ERROR_LINE = re.compile(r"\berror\b|Cannot build|Reason:|LOCKED_BY", re.IGNORECASE)


def caller() -> str | None:
    return next(
        (os.environ[name] for name in CALLER_VARIABLES if os.environ.get(name)), None
    )


def command_path(name: str) -> str | None:
    installed = f"/etc/profiles/per-user/{getpass.getuser()}/bin"
    return shutil.which(name, path=f"{os.environ.get('PATH', '')}:{installed}")


def delivered(command: list[str]) -> bool:
    executable = command_path(command[0])
    if executable is None:
        return False
    try:
        return (
            subprocess.run(
                [executable, *command[1:]],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=DELIVERY_TIMEOUT_SECONDS,
                check=False,
            ).returncode
            == 0
        )
    except (OSError, subprocess.TimeoutExpired):
        return False


def tell_session(session: str, text: str) -> bool:
    return delivered(["a2a", "notify", session, text, "--sender", "rebuild"])


def tell_lucas(text: str) -> None:
    if not delivered(["agent-notify", "rebuild", text, "--without-reopen"]):
        print(f"Lucas could not be told on Discord: {text}", flush=True)


def machine() -> str:
    return os.environ["REBUILD_MACHINE_ALIAS"]


def quoted_errors(log_path: Path) -> str:
    lines = log_path.read_text(errors="replace").splitlines()
    errors = [line.strip()[:QUOTED_LINE_CHARACTERS] for line in lines]
    return "\n".join(
        [line for line in errors if ERROR_LINE.search(line)][-QUOTED_ERROR_LINES:]
    )


def tell_of_failure(callers: list[str], log_path: Path) -> bool:
    text = (
        f"The rebuild on {machine()} that carries your change failed, so nothing in it "
        "went live. If your change broke it, fix it, push and run `rebuild` once more. "
        f"If another change did, leave it to its author.\n{quoted_errors(log_path)}\n"
        f"Whole log: {log_path}"
    )
    if any(name.startswith(WATCHING_PREFIX) for name in callers):
        return True
    sessions = {name.removeprefix(EVERY_OUTCOME_PREFIX) for name in callers}
    if any([tell_session(session, text) for session in sorted(sessions)]):
        return True
    tell_lucas(
        f"A rebuild on {machine()} failed and no session that asked for it is open, "
        f"so the steward looks at it.\n{quoted_errors(log_path)}\n"
        f"Whole log: {log_path}"
    )
    return False


def tell_of_success(callers: list[str], packages_are_pending: bool) -> None:
    later = (
        " Changed packages are still being built and go live by themselves."
        if packages_are_pending
        else ""
    )
    for name in callers:
        if name.startswith(EVERY_OUTCOME_PREFIX):
            tell_session(
                name.removeprefix(EVERY_OUTCOME_PREFIX),
                f"Your change is live on {machine()}.{later}",
            )


def tell_of_cancellation(callers: list[str]) -> None:
    for name in callers:
        session = name.removeprefix(EVERY_OUTCOME_PREFIX)
        if not name.startswith(WATCHING_PREFIX) and session != caller():
            tell_session(
                session,
                f"The rebuild on {machine()} that carries your change was cancelled. "
                "The next pushed change or `rebuild` takes yours along.",
            )
