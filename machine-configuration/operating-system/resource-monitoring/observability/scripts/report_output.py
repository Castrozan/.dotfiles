def print_report(report):
    print(f"Feature activity · last {report['window_minutes']} minutes")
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
