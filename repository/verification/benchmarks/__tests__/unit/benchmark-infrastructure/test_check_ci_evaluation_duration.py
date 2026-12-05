import json

import yaml
from hypothesis import given, strategies

import check_ci_evaluation_duration as checker

CEILING = {"duration_seconds": 200, "max_allowed_seconds": 300}


def _baseline(directory, measurements):
    path = directory / "ci-evaluation-baseline.json"
    path.write_text(
        json.dumps(
            {
                "generated_at": "2026-12-05T22:30:00+00:00",
                "git_commit": "abc1234",
                "host": "github-actions ubuntu-latest",
                "config": "nix-lint evaluate steps",
                "threshold_percent": 150,
                "measurements": measurements,
            }
        )
    )
    return path


def _job(name, seconds, conclusion="success"):
    return {
        "name": name,
        "steps": [
            {
                "name": "Set up job",
                "conclusion": "success",
                "startedAt": "2026-12-05T20:00:00Z",
                "completedAt": "2026-12-05T20:00:02Z",
            },
            {
                "name": name,
                "conclusion": conclusion,
                "startedAt": "2026-12-05T20:00:02Z",
                "completedAt": f"2026-12-05T20:{(seconds + 2) // 60:02d}:{(seconds + 2) % 60:02d}Z",
            },
        ],
    }


@given(seconds=strategies.integers(min_value=0, max_value=3500))
def test_fails_exactly_when_the_step_exceeds_its_ceiling(tmp_path_factory, seconds):
    path = _baseline(tmp_path_factory.mktemp("baseline"), {"NixOS eval": CEILING})
    measured = checker.measured_step_durations({"jobs": [_job("NixOS eval", seconds)]})
    failures = checker.evaluation_duration_failures(path, measured)
    assert bool(failures) == (seconds > 300)


def test_only_the_step_named_after_its_job_is_measured():
    measured = checker.measured_step_durations({"jobs": [_job("NixOS eval", 90)]})
    assert measured == {"NixOS eval": 90}


def test_a_step_absent_from_the_run_attempt_is_not_judged(tmp_path):
    path = _baseline(tmp_path, {"NixOS eval": CEILING, "Darwin eval": CEILING})
    measured = checker.measured_step_durations(
        {"jobs": [_job("NixOS eval", 90), _job("Darwin eval", 900, "failure")]}
    )
    assert checker.evaluation_duration_failures(path, measured) == []


def test_baseline_names_match_the_evaluate_matrix(repository_root):
    workflow = yaml.safe_load(
        (repository_root / ".github/workflows/nix-lint.yml").read_text()
    )
    matrix_names = {
        entry["name"]
        for entry in workflow["jobs"]["evaluate"]["strategy"]["matrix"]["include"]
    }
    baseline = json.loads(checker.BASELINE_PATH.read_text())
    assert set(baseline["measurements"]) == matrix_names
    assert (
        checker.evaluation_duration_failures(
            checker.BASELINE_PATH, {name: 1 for name in matrix_names}
        )
        == []
    )
