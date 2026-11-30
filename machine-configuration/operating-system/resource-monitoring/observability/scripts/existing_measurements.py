import json
import math
from pathlib import Path

MAX_SOURCE_BYTES = 128 * 1024
DARWIN_SYSTEM_METRICS = {
    "family_rss_megabytes": ("family",),
    "load_average": ("window",),
    "memory_pressure_level": (),
    "swap_megabytes": ("kind",),
    "thermal_warning_clean": (),
}


def numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


def latest_rebuild():
    path = Path.home() / ".local/state/dotfiles/rebuild-memory/latest.json"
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
        "phases": [
            {
                "phase": phase["phase"],
                "wall_seconds": phase["wall_seconds"],
                "peak_rss_kib": phase.get("peak_rss_kib"),
            }
            for phase in value["phases"]
            if isinstance(phase, dict)
            and isinstance(phase.get("phase"), str)
            and numeric(phase.get("wall_seconds"))
        ],
    }


def recent_sampler_lines(path):
    with path.open("rb") as data:
        start = max(0, data.seek(0, 2) - MAX_SOURCE_BYTES)
        data.seek(start)
        if start:
            data.readline(MAX_SOURCE_BYTES)
        return data.read(MAX_SOURCE_BYTES).splitlines()


def sampler_measurements(lines):
    samples = {}
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        metric = record.get("metric")
        timestamp = record.get("timestamp")
        if type(metric) is not str or metric not in DARWIN_SYSTEM_METRICS:
            continue
        if type(timestamp) is not str or not numeric(record.get("value")):
            continue
        labels = record.get("labels", {})
        if not isinstance(labels, dict):
            continue
        dimensions = {
            name: labels[name]
            for name in DARWIN_SYSTEM_METRICS[metric]
            if isinstance(labels.get(name), str)
        }
        key = (metric, tuple(dimensions.items()))
        samples[key] = {
            "metric": metric,
            "value": record["value"],
            "timestamp": timestamp,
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
