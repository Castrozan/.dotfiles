import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import dataclass

HISTORY_FILE_NAME = "history.jsonl"
MAXIMUM_HISTORY_ENTRIES = 500


@dataclass(frozen=True)
class RebuildRun:
    action: str
    host: str
    started_at: str
    exit_status: int


def append_record(record):
    destination = os.environ.get("REBUILD_MEMORY_RECORDS")
    if not destination:
        return
    try:
        with Path(destination).open("a") as output:
            output.write(json.dumps(record) + "\n")
    except OSError as error:
        print(
            f"warning: cannot record rebuild memory metrics: {error}", file=sys.stderr
        )


def component_details(records):
    return {record["component"]: record for record in records if "component" in record}


def measurement_records(records):
    details = component_details(records)
    measurements = [dict(record) for record in records if "phase" in record]
    for measurement in measurements:
        measurement.update(details.get(measurement["phase"], {}))
        measurement["peak_rss_mib"] = measurement["peak_rss_kib"] / 1024
    return measurements


def source_context(records):
    return next(
        (record["sources"] for record in reversed(records) if "sources" in record), {}
    )


def create_report(records, rebuild_run):
    measurements = measurement_records(records)
    return {
        "host": rebuild_run.host,
        "action": rebuild_run.action,
        "started_at": rebuild_run.started_at,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "exit_status": rebuild_run.exit_status,
        "sources": source_context(records),
        "scope": "Peak RSS of command process trees; shared Nix daemon workers are outside these measurements. Isolated component peaks overlap and must not be added.",
        "phases": [
            value
            for value in measurements
            if not value["phase"].startswith("component_")
        ],
        "components": [
            value for value in measurements if value["phase"].startswith("component_")
        ],
    }


def write_report(destination, report):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=destination.parent, delete=False
    ) as output:
        temporary = Path(output.name)
        json.dump(report, output, indent=2)
        output.write("\n")
    try:
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def parse_timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def total_wall_seconds(report):
    started = parse_timestamp(report["started_at"])
    finished = parse_timestamp(report["finished_at"])
    return round((finished - started).total_seconds(), 2)


def budget_verdict(report, budgets):
    host_budget = budgets.get("hosts", {}).get(report["host"])
    if host_budget is None or report["components"]:
        return None
    baseline_seconds = host_budget["baseline_seconds"]
    allowed_seconds = round(baseline_seconds * budgets["threshold_percent"] / 100, 2)
    wall_seconds = total_wall_seconds(report)
    return {
        "total_wall_seconds": wall_seconds,
        "baseline_seconds": baseline_seconds,
        "allowed_seconds": allowed_seconds,
        "over_budget": wall_seconds > allowed_seconds,
    }


def over_budget_message(report, verdict):
    phase = max(report["phases"], key=lambda value: value["wall_seconds"], default=None)
    slowest = (
        f"; slowest phase {phase['phase']} took {phase['wall_seconds']:.0f}s"
        if phase
        else ""
    )
    return (
        f"warning: rebuild on {report['host']} took {verdict['total_wall_seconds']:.0f}s, "
        f"over its {verdict['allowed_seconds']:.0f}s budget "
        f"(baseline {verdict['baseline_seconds']:.0f}s){slowest}"
    )


def append_history(directory, entry):
    history = Path(directory) / HISTORY_FILE_NAME
    lines = history.read_text().splitlines() if history.exists() else []
    lines.append(json.dumps(entry))
    history.write_text("\n".join(lines[-MAXIMUM_HISTORY_ENTRIES:]) + "\n")


def record_rebuild_duration(report, directory, budgets_path):
    try:
        budgets = json.loads(Path(budgets_path).read_text()) if budgets_path else {}
        verdict = budget_verdict(report, budgets)
        append_history(directory, {**report, "budget": verdict})
        if verdict and verdict["over_budget"]:
            print(over_budget_message(report, verdict), file=sys.stderr)
    except (OSError, ValueError, KeyError) as error:
        print(f"warning: cannot check rebuild time budget: {error}", file=sys.stderr)


def publish_report(records_path, directory, rebuild_run):
    if rebuild_run.exit_status == 99:
        return
    records = [json.loads(line) for line in Path(records_path).read_text().splitlines()]
    if not records:
        return
    report = create_report(records, rebuild_run)
    destination = Path(directory) / "latest.json"
    write_report(destination, report)
    print(f"Rebuild memory metrics: {destination}")
    record_rebuild_duration(report, directory, os.environ.get("REBUILD_TIME_BUDGETS"))
    if report["components"]:
        destination = Path(directory) / "latest-components.json"
        write_report(destination, report)
        print(f"Component memory metrics: {destination}")
    else:
        print("Run rebuild --measure-memory to refresh isolated component peaks.")
