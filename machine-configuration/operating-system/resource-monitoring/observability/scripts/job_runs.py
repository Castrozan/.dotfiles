import json
import os
import plistlib
import re
import subprocess
import sys
from collections import defaultdict
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path

JOURNAL_STARTING = "7d4958e842da4a758f6c1cdc7b36dcc5"
JOURNAL_FINISHED = "39f53479d3a045ac8e11786248231fbf"
JOURNAL_START_FAILED = "be02cf6855d2428ba40df7e9d022f03d"
JOURNAL_UNIT_FAILED = "d9b373ed55a64feb8242e02dbe79a49c"
JOURNAL_RESOURCES = "ae8f7b866b0347b9af31fe1c80b127c0"
JOURNAL_MESSAGES = (
    JOURNAL_STARTING,
    JOURNAL_FINISHED,
    JOURNAL_START_FAILED,
    JOURNAL_UNIT_FAILED,
    JOURNAL_RESOURCES,
)
JOURNAL_FIELDS = (
    "MESSAGE_ID",
    "USER_UNIT",
    "UNIT",
    "USER_INVOCATION_ID",
    "INVOCATION_ID",
)
LAUNCHD_LOG_DIRECTORY = Path("/private/var/log/com.apple.xpc.launchd")
LAUNCHD_EXIT = re.compile(
    r"(?P<ended>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+) "
    r"\(gui/\d+/(?P<label>\S+) \[\d+\]\) <\w+>: "
    r"exited due to (?P<reason>.+), ran for (?P<milliseconds>\d+)ms"
)
MAX_RECORD_BYTES = 1024 * 1024
QUERY_TIMEOUT_SECONDS = 30


def scheduled_jobs() -> dict[str, dict]:
    return _launchd_jobs() if sys.platform == "darwin" else _systemd_jobs()


def job_runs(minutes: int) -> list[dict]:
    since = datetime.now(UTC) - timedelta(minutes=minutes)
    if sys.platform == "darwin":
        recorded = _recorded_runs()
        runs = recorded + _unrecorded_launchd_runs(recorded)
    else:
        runs = _journal_runs(minutes)
    jobs = scheduled_jobs()
    return sorted(
        (
            run
            for run in runs
            if run["job"] in jobs and datetime.fromisoformat(run["ended"]) >= since
        ),
        key=lambda run: run["ended"],
    )


def summarize_jobs(minutes: int) -> list[dict]:
    runs_by_job = defaultdict(list)
    for run in job_runs(minutes):
        runs_by_job[run["job"]].append(run)
    rows = []
    for name, job in sorted(scheduled_jobs().items()):
        runs = runs_by_job[name]
        last = runs[-1] if runs else None
        rows.append(
            {
                "job": name,
                "runs": len(runs),
                "failures": sum(run["result"] == "failed" for run in runs),
                "last_result": last["result"] if last else None,
                "last_started": last["started"] if last else None,
                "last_seconds": last["seconds"] if last else None,
                "next": job["next"],
            }
        )
    return rows


def record_finished_runs() -> None:
    if sys.platform != "darwin":
        return
    path = _record_path()
    runs = _unrecorded_launchd_runs(_recorded_runs())
    if not runs:
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > MAX_RECORD_BYTES:
        path.replace(path.with_suffix(".jsonl.1"))
    with path.open("a", encoding="utf-8") as record:
        record.writelines(json.dumps(run) + "\n" for run in runs)


def _query(command: list[str]) -> str:
    return subprocess.run(
        command,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
        timeout=QUERY_TIMEOUT_SECONDS,
    ).stdout


def _systemd_jobs() -> dict[str, dict]:
    jobs = {}
    for manager in ("--system", "--user"):
        timers = json.loads(
            _query(["systemctl", manager, "list-timers", "--all", "--output=json"])
        )
        for timer in timers:
            upcoming = timer.get("next")
            jobs[timer["activates"].removesuffix(".service")] = {
                "next": _utc(upcoming / 1_000_000) if upcoming else None
            }
    return jobs


def _utc(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, UTC).isoformat(timespec="seconds")


def _journal_runs(minutes: int) -> list[dict]:
    output = _query(
        [
            "journalctl",
            "--no-pager",
            "--output=json",
            f"--output-fields={','.join(JOURNAL_FIELDS)}",
            f"--since={minutes} minutes ago",
            *(f"MESSAGE_ID={message}" for message in JOURNAL_MESSAGES),
        ]
    )
    events_by_run = defaultdict(dict)
    for line in output.splitlines():
        record = json.loads(line)
        unit = record.get("USER_UNIT") or record.get("UNIT")
        invocation = record.get("USER_INVOCATION_ID") or record.get("INVOCATION_ID")
        if unit and invocation:
            moment = int(record["__REALTIME_TIMESTAMP"]) / 1_000_000
            events_by_run[unit, invocation][record["MESSAGE_ID"]] = moment
    return [_journal_run(unit, events) for (unit, _), events in events_by_run.items()]


def _journal_run(unit: str, events: dict[str, float]) -> dict:
    started, ended = min(events.values()), max(events.values())
    if JOURNAL_START_FAILED in events or JOURNAL_UNIT_FAILED in events:
        result = "failed"
    elif JOURNAL_FINISHED in events or JOURNAL_RESOURCES in events:
        result = "ok"
    else:
        result = "unfinished"
    return {
        "job": unit.removesuffix(".service"),
        "started": _utc(started),
        "ended": _utc(ended),
        "seconds": round(ended - started, 1),
        "result": result,
    }


def _launchd_jobs() -> dict[str, dict]:
    jobs = {}
    for path in (Path.home() / "Library/LaunchAgents").glob("*.plist"):
        with path.open("rb") as stream:
            agent = plistlib.load(stream)
        if agent.get("StartInterval") or agent.get("StartCalendarInterval"):
            jobs[_job_name(agent["Label"])] = {"next": None}
    return jobs


def _job_name(label: str) -> str:
    return label.removeprefix("com.dotfiles.")


def _launchd_runs() -> list[dict]:
    jobs = _launchd_jobs()
    runs = []
    for path in LAUNCHD_LOG_DIRECTORY.glob("launchd.log*"):
        with suppress(FileNotFoundError), path.open(errors="replace") as log:
            for match in filter(None, map(LAUNCHD_EXIT.match, log)):
                if _job_name(match["label"]) in jobs:
                    runs.append(_launchd_run(match))
    return sorted(runs, key=lambda run: run["ended"])


def _launchd_run(match: re.Match) -> dict:
    seconds = int(match["milliseconds"]) / 1000
    ended = datetime.fromisoformat(match["ended"]).astimezone(UTC)
    if match["reason"] == "exit(0)":
        result = "ok"
    elif match["reason"].startswith("SIGTERM"):
        result = "stopped"
    else:
        result = "failed"
    return {
        "job": _job_name(match["label"]),
        "started": (ended - timedelta(seconds=seconds)).isoformat(),
        "ended": ended.isoformat(),
        "seconds": round(seconds, 1),
        "result": result,
    }


def _unrecorded_launchd_runs(recorded: list[dict]) -> list[dict]:
    newest = recorded[-1]["ended"] if recorded else ""
    return [run for run in _launchd_runs() if run["ended"] > newest]


def _record_path() -> Path:
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    return state / "dotfiles" / "observability" / "job-runs.jsonl"


def _recorded_runs() -> list[dict]:
    path = _record_path()
    runs = []
    for part in (path.with_suffix(".jsonl.1"), path):
        with suppress(FileNotFoundError):
            runs.extend(map(json.loads, part.read_text(encoding="utf-8").splitlines()))
    return runs
