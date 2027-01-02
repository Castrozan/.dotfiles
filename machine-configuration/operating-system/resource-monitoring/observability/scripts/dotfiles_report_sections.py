import json
import math
import os
import sys
from pathlib import Path

MAX_SOURCE_BYTES = 128 * 1024
MEMORY_GUARD_LOG = Path("/var/log/memory-guard.log")
SHOWN_MEMORY_GUARD_EVENTS = 5
DARWIN_SYSTEM_METRICS = {
    "family_rss_megabytes": ("family",),
    "load_average": ("window",),
    "memory_pressure_level": (),
    "swap_megabytes": ("kind",),
    "thermal_warning_clean": (),
}


def numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


def rebuild_phases(phases):
    return [
        {
            "phase": phase["phase"],
            "wall_seconds": phase["wall_seconds"],
            "peak_rss_kib": phase.get("peak_rss_kib"),
        }
        for phase in phases
        if isinstance(phase, dict)
        and isinstance(phase.get("phase"), str)
        and numeric(phase.get("wall_seconds"))
    ]


def latest_rebuild():
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    path = state / "dotfiles/rebuild-memory/latest.json"
    try:
        with path.open("rb") as report:
            value = json.loads(report.read(MAX_SOURCE_BYTES))
    except (OSError, ValueError):
        return None
    if not isinstance(value, dict) or not isinstance(value.get("phases"), list):
        return None
    return {
        "finished_at": value.get("finished_at"),
        "exit_status": value.get("exit_status"),
        "phases": rebuild_phases(value["phases"]),
    }


def recent_sampler_lines(path):
    with path.open("rb") as data:
        start = max(0, data.seek(0, 2) - MAX_SOURCE_BYTES)
        data.seek(start)
        if start:
            data.readline(MAX_SOURCE_BYTES)
        return data.read(MAX_SOURCE_BYTES).splitlines()


def sampler_record(line):
    try:
        record = json.loads(line)
    except ValueError:
        return None
    if not isinstance(record, dict):
        return None
    if valid_sample(record):
        return record
    return None


def valid_sample(record):
    metric = record.get("metric")
    return (
        isinstance(metric, str)
        and metric in DARWIN_SYSTEM_METRICS
        and isinstance(record.get("timestamp"), str)
        and numeric(record.get("value"))
    )


def sampler_dimensions(metric, labels):
    if not isinstance(labels, dict):
        return {}
    return {
        name: labels[name]
        for name in DARWIN_SYSTEM_METRICS[metric]
        if isinstance(labels.get(name), str)
    }


def sampler_measurements(lines):
    samples = {}
    for line in lines:
        if not (record := sampler_record(line)):
            continue
        metric = record["metric"]
        dimensions = sampler_dimensions(metric, record.get("labels"))
        key = (metric, tuple(dimensions.items()))
        samples[key] = {
            "metric": metric,
            "value": record["value"],
            "timestamp": record["timestamp"],
            "labels": dimensions,
        }
    return list(samples.values())


def latest_sampler_measurements():
    directory = Path.home() / ".local/state/performance-metrics"
    try:
        path = max(directory.glob("performance-????-??.jsonl"), default=None)
        return sampler_measurements(recent_sampler_lines(path)) if path else []
    except OSError:
        return []


def print_latest_rebuild():
    rebuild = latest_rebuild()
    if not rebuild:
        return
    print(f"  finished {rebuild['finished_at']}, exit {rebuild['exit_status']}")
    for phase in rebuild["phases"]:
        print(f"  {phase['phase']:27} {phase['wall_seconds']:8.2f} s")


def print_host_samples():
    for sample in latest_sampler_measurements():
        labels = ",".join(sample["labels"].values())
        name = f"{sample['metric']}[{labels}]" if labels else sample["metric"]
        print(f"  {name:34} {sample['value']:12.2f}  {sample['timestamp']}")


def memory_guard_events():
    try:
        lines = recent_sampler_lines(MEMORY_GUARD_LOG)
    except OSError:
        return []
    events = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("event") != "started":
            events.append(event)
    return events[-SHOWN_MEMORY_GUARD_EVENTS:]


def print_memory_guard_events():
    for event in memory_guard_events():
        subject = next(
            (event[key] for key in ("command", "largest", "reason") if event.get(key)),
            event.get("pids", ""),
        )
        print(
            f"  {event['time']}  {event['event']}  {event.get('footprint', '')}  {subject}"
        )


if __name__ == "__main__":
    {
        "rebuild": print_latest_rebuild,
        "samples": print_host_samples,
        "memory-guard": print_memory_guard_events,
    }[sys.argv[1]]()
