import itertools
from pathlib import Path
import re
import shutil
import subprocess

import pytest
import yaml


REPOSITORY = Path(__file__).resolve().parents[5]
WORKFLOW = REPOSITORY / ".github/workflows/nix-lint.yml"
RESULTS = ("success", "failure", "cancelled", "skipped")


def required_check():
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]
    candidates = [
        (identifier, job)
        for identifier, job in jobs.items()
        if job.get("name") == "Nix Lint"
    ]
    assert len(candidates) == 1
    identifier, gate = candidates[0]
    assert set(gate["needs"]) == set(jobs) - {identifier}
    assert gate["if"] == "${{ always() }}"
    return gate


def flake_checks_command():
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]
    entries = [
        entry
        for entry in jobs["evaluate"]["strategy"]["matrix"]["include"]
        if entry["name"] == "Nix flake checks"
    ]
    assert len(entries) == 1
    return entries[0]["command"]


def test_flake_checks_job_ends_on_the_complete_fresh_flake_check_verdict():
    command_lines = flake_checks_command().strip().splitlines()
    verdict = command_lines[-1]
    assert verdict.startswith("nix flake check --keep-going")
    assert "--no-build" not in verdict
    assert "--no-eval-cache" in verdict


GATE_DEPENDENCIES = sorted(required_check()["needs"])


@pytest.mark.parametrize(
    "dependency_results",
    list(itertools.product(RESULTS, repeat=len(GATE_DEPENDENCIES))),
)
def test_required_nix_check_propagates_dependency_results(dependency_results):
    step = required_check()["steps"][0]
    outcomes = dict(zip(GATE_DEPENDENCIES, dependency_results, strict=True))
    environment = {}
    for name, expression in step["env"].items():
        match = re.fullmatch(r"\$\{\{ needs\.([\w-]+)\.result \}\}", expression)
        assert match is not None
        environment[name] = outcomes[match.group(1)]
    assert set(environment.values()) <= set(RESULTS)
    assert len(step["env"]) == len(GATE_DEPENDENCIES)
    result = subprocess.run(
        [shutil.which("bash"), "-e", "-c", step["run"]],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=5,
    )
    assert (result.returncode == 0) == all(
        outcome == "success" for outcome in outcomes.values()
    )
