import subprocess
from unittest.mock import MagicMock, patch

import benchmark_core
import benchmark_rebuild
import pytest
import rebuild_benchmarks.execution
from benchmark_core import CommandMeasurement


def _empty_results_file(tmp_path):
    results_file = tmp_path / "results.csv"
    results_file.write_text(benchmark_rebuild.CSV_HEADER + "\n")
    return results_file


class TestBenchmarkCommands:
    def test_eval_measures_the_host_configuration_without_building_it(self):
        chise = benchmark_core.BenchmarkTarget(
            "chise", "nixos", "nixosConfigurations.chise.config.system.build.toplevel"
        )
        eval_command = rebuild_benchmarks.execution.get_benchmark_commands(chise)[
            "eval"
        ]

        assert eval_command.startswith("nix eval ")
        assert eval_command.endswith(f"#{chise.flake_output}.drvPath --raw")

    def test_every_command_reads_the_flake_with_its_private_submodule(self):
        kira = benchmark_core.BenchmarkTarget(
            "kira", "darwin", "darwinConfigurations.kira.system"
        )
        commands = rebuild_benchmarks.execution.get_benchmark_commands(kira)

        for benchmark_type in ("eval", "dry-run", "build"):
            assert "git+file://" in commands[benchmark_type], benchmark_type
            assert "?submodules=1#" in commands[benchmark_type], benchmark_type

    def test_rebuild_is_timed_until_it_finishes_instead_of_its_background_start(self):
        kira = benchmark_core.BenchmarkTarget(
            "kira", "darwin", "darwinConfigurations.kira.system"
        )
        rebuild_command = rebuild_benchmarks.execution.get_benchmark_commands(kira)[
            "rebuild"
        ]

        assert rebuild_command.split() == ["rebuild", "--foreground"]


class TestRunAndRecordBenchmark:
    def test_records_a_successful_command(self, tmp_path):
        results_file = _empty_results_file(tmp_path)

        with (
            patch(
                "benchmark_core.measure_shell_command",
                return_value=CommandMeasurement(True, 2.5),
            ),
            patch(
                "benchmark_core.get_current_git_short_commit",
                return_value="abc1234",
            ),
        ):
            measurement = rebuild_benchmarks.execution.run_and_record_benchmark(
                "eval", "true", "kira/darwin", results_file
            )

        assert measurement.succeeded is True
        lines = results_file.read_text().strip().split("\n")
        assert len(lines) == 2
        assert "2.500" in lines[1]

    @pytest.mark.parametrize(
        ("result", "error"),
        [
            (MagicMock(returncode=1), None),
            (None, subprocess.TimeoutExpired("nix", 1)),
            (None, OSError("no such binary")),
        ],
        ids=["nonzero", "timeout", "cannot-start"],
    )
    def test_records_nothing_for_a_failed_command(self, tmp_path, result, error):
        results_file = _empty_results_file(tmp_path)

        with patch(
            "benchmark_core.subprocess.run",
            return_value=result,
            side_effect=error,
        ):
            measurement = rebuild_benchmarks.execution.run_and_record_benchmark(
                "eval", "nix", "kira/darwin", results_file
            )

        assert measurement.succeeded is False
        assert results_file.read_text() == benchmark_rebuild.CSV_HEADER + "\n"
