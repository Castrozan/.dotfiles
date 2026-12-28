from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

from health_probes.probe_execution import ProbeOutcome

CRASH_LOOP_RESTARTS = 5
SETTLED_SECONDS = 600
STUCK_JOB_HOURS = 6
REBUILD_STOP_STATUS = "-15"
EXITED_BY_ITSELF = "1"
SYSTEMD_UNIT_PATTERNS = ("*.service", "*.timer", "*.path", "*.socket", "*.mount")
SYSTEMD_PROPERTIES = (
    "Id",
    "ActiveState",
    "SubState",
    "Result",
    "NRestarts",
    "Transient",
    "TriggeredBy",
    "UnitFileState",
    "ActiveEnterTimestamp",
    "InactiveExitTimestamp",
    "InactiveEnterTimestamp",
    "ExecMainCode",
    "ExecMainStatus",
)


def job_outcomes() -> list[ProbeOutcome]:
    if shutil.which("systemctl"):
        outcomes = _systemd_outcomes("--user") + _systemd_outcomes("--system")
    else:
        outcomes = _launchd_outcomes()
    if any(outcome.status == "fail" for outcome in outcomes):
        return outcomes
    return [ProbeOutcome("job", "background jobs", "pass", ""), *outcomes]


def _command_output(command: list[str]) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def _systemd_outcomes(manager: str) -> list[ProbeOutcome]:
    output = _command_output(
        [
            "systemctl",
            manager,
            "show",
            *SYSTEMD_UNIT_PATTERNS,
            "--all",
            "--timestamp=unix",
            f"--property={','.join(SYSTEMD_PROPERTIES)}",
        ]
    )
    outcomes = []
    for block in output.strip().split("\n\n"):
        unit = dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
        if unit.get("Transient") == "yes":
            continue
        name = unit["Id"].removesuffix(".service")
        problem = _systemd_problem(unit)
        if problem:
            log = f"journalctl {manager} -u {name}"
            outcomes.append(ProbeOutcome("job", name, "fail", f"{problem}, {log}"))
        elif unit["ActiveState"] in ("activating", "deactivating"):
            outcomes.append(ProbeOutcome("job", name, "skip", "running now"))
    return outcomes


def _seconds_since(timestamp: str) -> float:
    return time.time() - float(timestamp.removeprefix("@") or "0")


def _moment_ended(unit: dict[str, str]) -> str:
    ended = unit["InactiveEnterTimestamp"].removeprefix("@")
    return time.strftime("%d %b %H:%M", time.localtime(float(ended or time.time())))


def _last_scheduled_run_failed(unit: dict[str, str]) -> bool:
    return (
        unit["ActiveState"] == "inactive"
        and ".timer" in unit.get("TriggeredBy", "")
        and unit.get("ExecMainCode") == EXITED_BY_ITSELF
        and unit.get("ExecMainStatus") != "0"
    )


def _systemd_problem(unit: dict[str, str]) -> str:
    if unit["ActiveState"] == "failed":
        return f"failed on {_moment_ended(unit)} ({unit['Result']})"
    if _last_scheduled_run_failed(unit):
        return f"failed on {_moment_ended(unit)} (status {unit['ExecMainStatus']})"
    if unit["Id"].endswith(".timer"):
        stopped = unit["ActiveState"] == "inactive"
        return (
            "timer is stopped" if stopped and unit["UnitFileState"] == "enabled" else ""
        )
    if int(unit.get("NRestarts") or 0) >= CRASH_LOOP_RESTARTS and (
        unit["SubState"].startswith("auto-restart")
        or _seconds_since(unit["ActiveEnterTimestamp"]) < SETTLED_SECONDS
    ):
        return f"keeps restarting ({unit['NRestarts']} times)"
    if (
        unit["ActiveState"] == "activating"
        and ".timer" in unit.get("TriggeredBy", "")
        and _seconds_since(unit["InactiveExitTimestamp"]) > STUCK_JOB_HOURS * 3600
    ):
        return f"still running after {STUCK_JOB_HOURS} hours"
    return ""


def _launchd_outcomes() -> list[ProbeOutcome]:
    own_labels = {
        path.stem for path in (Path.home() / "Library/LaunchAgents").glob("*.plist")
    }
    outcomes = []
    for line in _command_output(["launchctl", "list"]).splitlines()[1:]:
        process, status, label = line.split("\t")
        if label not in own_labels:
            continue
        if process == "-" and status not in ("0", REBUILD_STOP_STATUS):
            outcomes.append(
                ProbeOutcome("job", label, "fail", f"stopped with status {status}")
            )
    return outcomes
