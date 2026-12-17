import time

import benchmark_core
import desktop_benchmarks.measurement


def bench_wezterm_launch() -> benchmark_core.CommandMeasurement:
    measurement = desktop_benchmarks.measurement.measure_process_launch(
        ["wezterm", "start", "--", "sleep", "0.5"],
        1.5,
        5,
    )
    time.sleep(0.3)
    return measurement
