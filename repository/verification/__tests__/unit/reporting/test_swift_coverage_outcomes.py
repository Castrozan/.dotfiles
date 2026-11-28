import importlib.util
import subprocess
import sys
from pathlib import Path
from defusedxml import ElementTree

import pytest


COVER_DIRECTORY = Path(__file__).resolve().parents[3] / "cover"
sys.path.insert(0, str(COVER_DIRECTORY))
specification = importlib.util.spec_from_file_location(
    "swift_coverage", COVER_DIRECTORY / "swift-coverage.py"
)
swift_coverage = importlib.util.module_from_spec(specification)
specification.loader.exec_module(swift_coverage)


def test_writes_report_before_failing(monkeypatch, tmp_path):
    def fail(*arguments, **options):
        raise subprocess.CalledProcessError(1, ["binary"])

    monkeypatch.setattr(swift_coverage.subprocess, "run", fail)
    monkeypatch.setenv("DOTFILES_TEST_REPORT_DIRECTORY", str(tmp_path))
    outcome = swift_coverage._run_switcher_suite(Path("binary"), {})

    with pytest.raises(
        SystemExit, match="workspace-window-switcher swift-sources/__tests__"
    ):
        swift_coverage._write_junit_report([outcome])

    document = ElementTree.parse(tmp_path / "swift-junit.xml").getroot()
    assert document.get("tests") == "1"
    assert document.get("failures") == "1"
    assert document.find("testcase/failure") is not None


def test_passing_suite_writes_report_without_failing(monkeypatch, tmp_path):
    monkeypatch.setattr(
        swift_coverage.subprocess, "run", lambda *arguments, **options: None
    )
    monkeypatch.setenv("DOTFILES_TEST_REPORT_DIRECTORY", str(tmp_path))

    swift_coverage._write_junit_report(
        [swift_coverage._run_switcher_suite(Path("binary"), {})]
    )

    document = ElementTree.parse(tmp_path / "swift-junit.xml").getroot()
    assert document.get("failures") == "0"
    assert (
        document.find("testcase").get("name")
        == "workspace-window-switcher swift-sources/__tests__"
    )
