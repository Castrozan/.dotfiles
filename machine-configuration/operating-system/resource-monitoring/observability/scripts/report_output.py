from datetime import datetime


def local_time(timestamp):
    if timestamp is None:
        return "-"
    return datetime.fromisoformat(timestamp).astimezone().strftime("%d %b %H:%M")


def duration(seconds):
    if seconds is None:
        return "-"
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes}m{rest:02}s" if minutes else f"{seconds:.1f}s"


def print_jobs(jobs):
    width = max([3, *(len(row["job"]) for row in jobs)])
    print(
        f"{'JOB':{width}} {'RUNS':>5} {'FAILED':>7}  {'LAST RUN':13}"
        f" {'TOOK':>7}  {'RESULT':10} NEXT"
    )
    for row in jobs:
        print(
            f"{row['job']:{width}} {row['runs']:5} {row['failures']:7}"
            f"  {local_time(row['last_started']):13}"
            f" {duration(row['last_seconds']):>7}"
            f"  {row['last_result'] or '-':10} {local_time(row['next'])}"
        )


def print_job_runs(runs):
    if not runs:
        print("No runs recorded in this window")
        return
    print(f"{'STARTED':13} {'TOOK':>7}  RESULT")
    for run in runs:
        print(
            f"{local_time(run['started']):13} {duration(run['seconds']):>7}"
            f"  {run['result']}"
        )


def print_problems(problems):
    print("Problems at the last health check")
    if not problems:
        print("  none")
    for problem in problems:
        reason = f": {problem['reason']}" if problem["reason"] else ""
        print(f"  {problem['problem']}{reason}")


def print_report(report):
    print_problems(report["problems"])
    print(f"\nScheduled jobs · last {report['window_minutes']} minutes")
    print_jobs(report["jobs"])
    print(f"\nFeature activity · last {report['window_minutes']} minutes")
    if report["features"]:
        print(f"{'FEATURE':30} {'COUNT':>6} {'FAILED':>7} {'P95 MS':>10}  LAST SEEN")
        for row in report["features"]:
            print(
                f"{row['feature']:30} {row['count']:6} {row['failures']:7}"
                f" {row['p95_ms']:10.2f}  {row['last_seen']}"
            )
    print("Native app and command usage: dotfiles-observe launches")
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
