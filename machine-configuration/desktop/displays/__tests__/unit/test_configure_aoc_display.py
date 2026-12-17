import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ABSENT_MONITOR_RESPONSE = {
    "results": [
        {
            "feature": "connected",
            "issue": {
                "code": "noMatchingTarget",
                "message": "No display or virtual screen matched the selectors.",
            },
            "operation": "get",
            "status": "failed",
        }
    ],
    "summary": {"outcome": "noneSucceeded", "failed": 1, "succeeded": 0},
}


@pytest.fixture
def aoc_display():
    source = Path(__file__).parents[2] / "scripts" / "configure_aoc_display.py"
    specification = importlib.util.spec_from_file_location(
        "configure_aoc_display", source
    )
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def betterdisplay_returning(monkeypatch, module, returncode, stdout):
    def completed_process(command, **keywords):
        return subprocess.CompletedProcess(command, returncode, stdout, "")

    monkeypatch.setattr(module.subprocess, "run", completed_process)


def test_absent_monitor_with_failing_exit_status_reports_no_displays(
    monkeypatch, aoc_display
):
    betterdisplay_returning(
        monkeypatch, aoc_display, 1, json.dumps(ABSENT_MONITOR_RESPONSE)
    )

    assert (
        aoc_display.request(
            "get", aoc_display.DISPLAY_SELECTORS, "-connected", allow_absent=True
        )
        == []
    )
