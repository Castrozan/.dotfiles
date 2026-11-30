import heapq
import json
import time
from collections import Counter
from datetime import UTC, datetime

from launch_history import history_directory, read_launch_history

NANOSECONDS_PER_MINUTE = 60 * 1_000_000_000


class LaunchUsage:
    def __init__(self, query):
        self.query = query
        self.counts = Counter()
        self.gaps = Counter()
        self.first_record = None
        self.last_exec = None
        self.source_status = None
        self.handlers = {
            "status": self.record_status,
            "gap": self.record_gap,
            "exec": self.record_exec,
        }

    def add(self, record):
        timestamp = record["time_ns"]
        self.first_record = min(self.first_record or timestamp, timestamp)
        handler = self.handlers.get(record.get("record"))
        if handler:
            handler(record)

    def record_status(self, record):
        self.source_status = record

    def record_gap(self, record):
        self.gaps[record.get("reason", "unknown")] += record.get("lost", 1)

    def record_exec(self, record):
        timestamp = record["time_ns"]
        self.last_exec = max(self.last_exec or timestamp, timestamp)
        executable = record["executable"]
        if self.query in executable.casefold():
            self.counts[executable] += 1

    def summary(self, limit):
        return {
            "first_record_ns": self.first_record,
            "last_exec_ns": self.last_exec,
            "source_status": self.source_status,
            "gaps": dict(self.gaps),
            "matching_exec_count": self.counts.total(),
            "executables": [
                {"executable": executable, "count": count}
                for executable, count in self.counts.most_common(limit)
            ],
        }


def launch_usage(records, query, limit):
    usage = LaunchUsage(query)
    for record in records:
        usage.add(record)
    return usage.summary(limit)


def print_launch_usage(summary):
    if summary["first_record_ns"] is None:
        print("No native launch records for this window.")
        return
    start = datetime.fromtimestamp(summary["first_record_ns"] / 1e9, UTC).isoformat()
    count = summary["matching_exec_count"]
    print(f"Native launches: {count} matching since {start}")
    if source := summary["source_status"]:
        print(f"Latest source status: {source['source']} {source['state']}")
    for reason, count in summary["gaps"].items():
        print(f"Coverage gap: {reason} ({count})")
    print_executables(summary["executables"])


def print_executables(executables):
    for executable in executables:
        path = "".join(
            char if char.isprintable() else " " for char in executable["executable"]
        )
        print(f"{executable['count']:8}  {path}")


def execution_usage_command(args):
    cutoff = time.time_ns() - args.minutes * NANOSECONDS_PER_MINUTE
    records = read_launch_history(history_directory(), cutoff)
    match = args.match.casefold()
    if args.events:
        latest = heapq.nlargest(
            args.limit,
            (
                record
                for record in records
                if match in record.get("executable", "").casefold()
            ),
            key=lambda record: record["time_ns"],
        )
        for record in reversed(latest):
            print(json.dumps(record))
        return 0
    summary = launch_usage(records, match, args.limit)
    if args.json:
        print(json.dumps(summary))
    else:
        print_launch_usage(summary)
    return 0


def parse_output_limit(value):
    count = int(value)
    if not 1 <= count <= 1000:
        raise ValueError("limit must be between 1 and 1000")
    return count


def add_launches_command(commands, interval):
    parser = commands.add_parser(
        "launches", help="report native system executable launches"
    )
    parser.set_defaults(handler=execution_usage_command)
    parser.add_argument("--minutes", type=interval, default=1440)
    parser.add_argument("--limit", type=parse_output_limit, default=50)
    parser.add_argument(
        "--match", default="", help="filter executable paths by substring"
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="emit aggregate JSON")
    output.add_argument(
        "--events", action="store_true", help="emit recent native records as JSON Lines"
    )
