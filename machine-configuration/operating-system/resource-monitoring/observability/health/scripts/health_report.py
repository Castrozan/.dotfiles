from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import job_runs

CHECKS_BEFORE_REPORT = 2
CHECKS_BEFORE_RECOVERY = 2
LISTED_PROBLEMS = 8


def state_path() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    return Path(state_home) / "dotfiles" / "observability" / "health-problems.json"


def read_outcomes(health_command: str) -> list[dict]:
    check = subprocess.run([health_command, "--json"], capture_output=True, text=True)
    try:
        return json.loads(check.stdout)
    except json.JSONDecodeError:
        print(check.stderr, file=sys.stderr)
        return [
            {
                "category": "report",
                "name": "health",
                "status": "fail",
                "reason": "gave no readable result",
            }
        ]


def advance(problems: dict[str, dict], outcomes: list[dict]) -> dict[str, dict]:
    by_key = {f"{entry['category']}: {entry['name']}": entry for entry in outcomes}
    advanced = {}
    for key, entry in by_key.items():
        if entry["status"] != "fail":
            continue
        previous = problems.get(key, {"failed_checks": 0, "reported": False})
        advanced[key] = {
            "failing_now": True,
            "failed_checks": previous["failed_checks"] + 1,
            "healthy_checks": 0,
            "reported": previous["reported"],
            "reason": entry.get("reason", ""),
        }
    for key, previous in problems.items():
        if key in advanced:
            continue
        if by_key.get(key, {}).get("status") == "skip":
            advanced[key] = {**previous, "failing_now": False}
        elif (
            previous["reported"]
            and previous["healthy_checks"] + 1 < CHECKS_BEFORE_RECOVERY
        ):
            advanced[key] = {
                **previous,
                "failing_now": False,
                "healthy_checks": previous["healthy_checks"] + 1,
            }
    return advanced


def listed(keys: list[str], problems: dict[str, dict]) -> list[str]:
    lines = []
    for key in keys[:LISTED_PROBLEMS]:
        reason = problems[key]["reason"]
        label = key.replace(": ", " ", 1)
        lines.append(f"- {label}" + (f": {reason}" if reason else ""))
    if len(keys) > LISTED_PROBLEMS:
        lines.append(f"- and {len(keys) - LISTED_PROBLEMS} more")
    return lines


def message(machine: str, new: list[str], problems: dict[str, dict]) -> str:
    noun = "problem" if len(new) == 1 else "problems"
    lines = [f"{len(new)} new {noun} on {machine}", *listed(new, problems)]
    older = [
        key
        for key, problem in problems.items()
        if problem["reported"] and problem["failing_now"]
    ]
    if older:
        names = ", ".join(key.split(": ", 1)[1] for key in older[:LISTED_PROBLEMS])
        lines.append(f"Already reported and not fixed: {names}")
    lines.append(f"See everything: `dotfiles-observe health` on {machine}")
    return "\n".join(lines)


def main() -> None:
    health_command, machine, *notification_command = sys.argv[1:]
    path = state_path()
    problems = json.loads(path.read_text()) if path.exists() else {}
    problems = advance(problems, read_outcomes(health_command))
    new = [
        key
        for key, problem in problems.items()
        if not problem["reported"] and problem["failed_checks"] >= CHECKS_BEFORE_REPORT
    ]
    if new:
        text = message(machine, new, problems)
        subprocess.run([*notification_command, text], check=True)
        for key in new:
            problems[key]["reported"] = True
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(problems, indent=2))
    pending.replace(path)
    job_runs.record_finished_runs()


if __name__ == "__main__":
    main()
