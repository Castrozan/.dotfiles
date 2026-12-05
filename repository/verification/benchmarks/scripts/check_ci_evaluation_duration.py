import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

from benchmark_baseline import compare_measured_values, validate_tracked_baseline

BASELINE_PATH = Path(__file__).resolve().parent.parent / "ci-evaluation-baseline.json"
SAVE_BASELINE_INSTRUCTION = (
    "update ci-evaluation-baseline.json from recent green main runs"
)


def step_seconds(step):
    started = datetime.fromisoformat(step["startedAt"].replace("Z", "+00:00"))
    completed = datetime.fromisoformat(step["completedAt"].replace("Z", "+00:00"))
    return (completed - started).total_seconds()


def measured_step_durations(run_jobs):
    return {
        step["name"]: step_seconds(step)
        for job in run_jobs["jobs"]
        for step in job["steps"]
        if step["name"] == job["name"] and step["conclusion"] == "success"
    }


def evaluation_duration_failures(baseline_path, measured_seconds):
    validation = validate_tracked_baseline(
        baseline_path,
        "duration_seconds",
        "max_allowed_seconds",
        SAVE_BASELINE_INSTRUCTION,
    )
    if validation.failures:
        return validation.failures
    measurements = validation.document["measurements"]
    comparison = compare_measured_values(
        validation.document, measured_seconds, "max_allowed_seconds"
    )
    exceeded = [
        f"{name} took {measured_seconds[name]:.0f}s, over its "
        f"{measurements[name]['max_allowed_seconds']:.0f}s ceiling "
        f"({validation.document['threshold_percent']}% of the "
        f"{measurements[name]['duration_seconds']:.0f}s baseline)."
        for name in comparison.exceeded_names
    ]
    missing = [
        f"{name} has a baseline but no successful step in this run; "
        f"{SAVE_BASELINE_INSTRUCTION}."
        for name in comparison.missing_names
    ]
    return exceeded + missing


def main():
    if len(sys.argv) != 2:
        print(
            "usage: check_ci_evaluation_duration.py <gh run view --json jobs output>",
            file=sys.stderr,
        )
        return 2
    measured_seconds = measured_step_durations(
        json.loads(Path(sys.argv[1]).read_text())
    )
    failures = evaluation_duration_failures(BASELINE_PATH, measured_seconds)
    for failure in failures:
        print(f"::error::{failure}")
    for name, seconds in sorted(measured_seconds.items()):
        print(f"{name}: {seconds:.0f}s")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
