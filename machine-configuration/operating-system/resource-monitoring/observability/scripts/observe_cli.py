import argparse
import json
import math
import os
import platform
import subprocess
import sys
from collections import defaultdict
from contextlib import closing

from existing_measurements import latest_rebuild, latest_sampler_measurements
from feature_events import observe, read_feature_events, validate_feature_name
from native_logs import follow_native_logs, read_native_logs


def interval(value):
    minutes = int(value)
    if not 1 <= minutes <= 129600:
        raise argparse.ArgumentTypeError("minutes must be between 1 and 129600")
    return minutes


def report_features(events):
    by_feature = defaultdict(list)
    for event in events:
        by_feature[event["feature"]].append(event)
    rows = []
    for feature, samples in sorted(by_feature.items()):
        durations = sorted(sample["duration_ms"] for sample in samples)
        rows.append(
            {
                "feature": feature,
                "count": len(samples),
                "failures": sum(sample["status"] != 0 for sample in samples),
                "last_seen": max(sample["timestamp"] for sample in samples),
                "p95_ms": durations[math.ceil(len(durations) * 0.95) - 1],
            }
        )
    return rows


def print_report(report):
    print(f"Feature activity · last {report['window_minutes']} minutes")
    if report["features"]:
        print(f"{'FEATURE':30} {'COUNT':>6} {'FAILED':>7} {'P95 MS':>10}  LAST SEEN")
        for row in report["features"]:
            print(
                f"{row['feature']:30} {row['count']:6} {row['failures']:7}"
                f" {row['p95_ms']:10.2f}  {row['last_seen']}"
            )
    print("Usage outside recorded events is unknown.")
    if report["rebuild"]:
        print_rebuild(report["rebuild"])
    if report["host_metrics"]:
        print_host_metrics(report["host_metrics"])


def print_rebuild(rebuild):
    print(
        f"\nLatest rebuild · {rebuild['finished_at']} · exit {rebuild['exit_status']}"
    )
    for phase in rebuild["phases"]:
        print(f"  {phase['phase']:27} {phase['wall_seconds']:8.2f} s")


def print_host_metrics(samples):
    print("\nExisting host samples")
    for sample in samples:
        labels = ",".join(sample["labels"].values())
        name = f"{sample['metric']}[{labels}]" if labels else sample["metric"]
        print(f"  {name:34} {sample['value']:12.2f}  {sample['timestamp']}")


def report_command(args):
    report = {
        "window_minutes": args.minutes,
        "coverage": "instrumented operations only; other usage is unknown",
        "features": report_features(read_feature_events(args.minutes)),
        "rebuild": latest_rebuild(),
        "host_metrics": latest_sampler_measurements()
        if platform.system() == "Darwin"
        else [],
    }
    if args.json:
        print(json.dumps(report))
    else:
        print_report(report)
    return 0


def events_command(args):
    for event in read_feature_events(args.minutes):
        print(json.dumps(event))
    return 0


def print_log(record, structured):
    if structured:
        print(json.dumps(record), flush=True)
        return
    fields = [record["timestamp"], record["service"], record["message"]]
    line = "  ".join(
        "".join(character if character.isprintable() else " " for character in field)
        for field in fields
    )
    print(line, flush=True)


def logs_command(args):
    if args.follow:
        with closing(follow_native_logs(args.source)) as records:
            for record in records:
                print_log(record, args.json)
    else:
        for record in read_native_logs(args.source, args.minutes, args.limit):
            print_log(record, args.json)
    return 0


def run_command(args):
    command = args.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise ValueError("run requires a command after the feature name")

    def run():
        with subprocess.Popen(command) as process:
            status = process.wait()
        return status if status >= 0 else 128 - status

    return observe(args.feature, run)


def capture_command(_args):
    viewer = os.environ.get("DOTFILES_OBSERVE_OTEL_TUI")
    if not viewer:
        raise RuntimeError("Capture requires the packaged dotfiles-observe command")
    with subprocess.Popen([viewer, "--host", "127.0.0.1"]) as process:
        return process.wait()


def argument_parser():
    parser = argparse.ArgumentParser(description="Inspect local activity on demand.")
    commands = parser.add_subparsers(dest="command_name", required=True)
    report = commands.add_parser(
        "report", help="summarize usage, rebuild timings, and host samples"
    )
    report.set_defaults(handler=report_command)
    report.add_argument("--minutes", type=interval, default=1440)
    report.add_argument("--json", action="store_true")
    events = commands.add_parser(
        "events", help="emit recorded feature events as JSON Lines"
    )
    events.set_defaults(handler=events_command)
    events.add_argument("--minutes", type=interval, default=1440)
    logs = commands.add_parser("logs", help="read the native system log")
    logs.set_defaults(handler=logs_command)
    logs.add_argument("--source", help="systemd unit or macOS process/subsystem")
    logs.add_argument("--minutes", type=interval, default=5)
    logs.add_argument("--limit", type=int, default=50)
    logs.add_argument(
        "--follow", action="store_true", help="stream new records until interrupted"
    )
    logs.add_argument(
        "--json", action="store_true", help="emit each record as JSON Lines"
    )
    run = commands.add_parser(
        "run", help="measure a command without recording its arguments"
    )
    run.set_defaults(handler=run_command)
    run.add_argument("feature", type=validate_feature_name)
    run.add_argument("command", nargs=argparse.REMAINDER)
    capture = commands.add_parser(
        "capture",
        help="open a temporary loopback OTLP viewer",
        description=(
            "Open the trace viewer in this terminal. Point an instrumented app at "
            "http://127.0.0.1:4318 using OTLP/HTTP. Quit the viewer to stop capture."
        ),
    )
    capture.set_defaults(handler=capture_command)
    return parser


def main():
    args = argument_parser().parse_args()
    try:
        return args.handler(args)
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"dotfiles-observe: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
