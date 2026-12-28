import argparse
import json
import math
import os
import platform
import subprocess
import sys
from collections import defaultdict
from contextlib import closing

from execution_usage import add_launches_command
from existing_measurements import latest_rebuild, latest_sampler_measurements
from feature_events import observe, read_feature_events, validate_feature_name
from job_runs import job_runs, summarize_jobs
from native_logs import follow_native_logs, read_native_logs
from report_output import print_job_runs, print_jobs, print_report
from reported_problems import reported_problems

OTLP_GRPC_PORT, OTLP_HTTP_PORT = 14317, 14318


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


def report_command(args):
    report = {
        "window_minutes": args.minutes,
        "problems": reported_problems(),
        "jobs": summarize_jobs(args.minutes),
        "coverage": "feature instrumentation only; use launches for native execution history",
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


def jobs_command(args):
    if args.job:
        rows = [run for run in job_runs(args.minutes) if run["job"] == args.job]
        printer = print_job_runs
    else:
        rows = summarize_jobs(args.minutes)
        printer = print_jobs
    if args.json:
        print(json.dumps(rows))
    else:
        printer(rows)
    return 0


def health_command(arguments):
    program = os.environ.get("MACHINE_STATUS_HEALTH")
    if not program:
        raise RuntimeError("Health requires the packaged machine-status command")
    os.execv(program, [program, *arguments])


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
    viewer = os.environ.get("MACHINE_STATUS_OTEL_TUI")
    if not viewer:
        raise RuntimeError("Capture requires the packaged machine-status command")
    command = [
        viewer,
        "--host",
        "127.0.0.1",
        "--grpc",
        str(OTLP_GRPC_PORT),
        "--http",
        str(OTLP_HTTP_PORT),
        "--disable-internal-metrics",
    ]
    with subprocess.Popen(command) as process:
        return process.wait()


def argument_parser():
    parser = argparse.ArgumentParser(
        prog="machine-status",
        description=(
            "Show what is wrong on this machine, how its scheduled jobs ran, and "
            "its logs. Without a command it prints the report."
        ),
    )
    commands = parser.add_subparsers(dest="command_name", required=True)
    add_launches_command(commands, interval)
    report = commands.add_parser(
        "report",
        help="summarize problems, jobs, usage, rebuild timings, and host samples",
    )
    report.set_defaults(handler=report_command)
    report.add_argument("--minutes", type=interval, default=1440)
    report.add_argument("--json", action="store_true")
    jobs = commands.add_parser(
        "jobs", help="list scheduled jobs, or every run of one job"
    )
    jobs.set_defaults(handler=jobs_command)
    jobs.add_argument("job", nargs="?")
    jobs.add_argument("--minutes", type=interval, default=1440)
    jobs.add_argument("--json", action="store_true")
    commands.add_parser(
        "health", help="check services, agents, secrets, jobs and disk", add_help=False
    )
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
            f"http://127.0.0.1:{OTLP_HTTP_PORT} using OTLP/HTTP. Quit the viewer to stop capture."
        ),
    )
    capture.set_defaults(handler=capture_command)
    return parser


def main():
    try:
        if sys.argv[1:2] == ["health"]:
            return health_command(sys.argv[2:])
        args = argument_parser().parse_args(sys.argv[1:] or ["report"])
        return args.handler(args)
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"machine-status: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
