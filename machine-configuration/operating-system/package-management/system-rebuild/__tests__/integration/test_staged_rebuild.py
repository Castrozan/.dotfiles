import json
import subprocess
import pytest

from staged_rebuild_support import (
    SCRIPTS,
    build_staged_environment,
    read_events,
    write_prepared_request,
)


def run_staged(environment, action, request):
    return subprocess.run(
        [str(SCRIPTS / "staged-rebuild"), action, str(request)],
        env=environment,
        capture_output=True,
        text=True,
        timeout=5,
    )


def test_boot_specialisation_is_rejected_before_evaluation(
    managed_rebuild_environment, tmp_path
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    request = write_prepared_request(tmp_path, "boot", ["--specialisation", "desktop"])
    completed = run_staged(environment, "boot", request)
    assert completed.returncode != 0
    assert not read_events(tmp_path)
    assert not read_events(tmp_path, "native-events")


def test_native_validity_check_prevents_profile_change(
    managed_rebuild_environment, tmp_path
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    environment["TEST_INVALID_SYSTEM"] = "1"
    completed = run_staged(environment, "switch", write_prepared_request(tmp_path))
    assert completed.returncode != 0
    assert "native validity check failed" in completed.stderr
    assert not read_events(tmp_path, "native-events")


def test_prepared_action_mismatch_fails_before_any_client(
    managed_rebuild_environment, tmp_path
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    completed = run_staged(
        environment, "boot", write_prepared_request(tmp_path, "switch")
    )
    assert completed.returncode != 0
    assert not read_events(tmp_path)


def test_request_mutation_during_evaluation_cannot_turn_boot_into_live_activation(
    managed_rebuild_environment, tmp_path
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    request = write_prepared_request(tmp_path, "boot")
    environment["TEST_REWRITE_REQUEST"] = str(request)
    completed = run_staged(environment, "boot", request)
    assert completed.returncode == 0, completed.stderr
    activation = read_events(tmp_path, "native-events")
    assert activation[-1]["action"] == "boot"


@pytest.mark.parametrize("missing_source", [0, 1])
def test_source_manifest_omission_fails_before_any_privileged_client(
    managed_rebuild_environment, tmp_path, missing_source
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    request = write_prepared_request(tmp_path)
    prepared = json.loads(request.read_text())
    prepared["sources"].pop(missing_source)
    request.write_text(json.dumps(prepared))
    completed = run_staged(environment, "switch", request)
    assert completed.returncode == 1
    assert "not prefetched" in completed.stderr
    assert not read_events(tmp_path)


def test_switch_preserves_native_profile_specialisation_and_bootloader_options(
    managed_rebuild_environment, tmp_path
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    request = write_prepared_request(
        tmp_path,
        "switch",
        [
            "--profile-name",
            "custom",
            "--specialisation",
            "desktop",
            "--install-bootloader",
        ],
    )
    completed = run_staged(environment, "switch", request)
    assert completed.returncode == 0, completed.stderr
    native = read_events(tmp_path, "native-events")
    assert native[0]["profile"] == "custom"
    assert native[1]["specialisation"] == "desktop"
    assert native[1]["install_bootloader"] is True


@pytest.mark.parametrize("measure", [False, True])
def test_rebuild_records_phases_and_only_runs_requested_component_evaluations(
    managed_rebuild_environment, tmp_path, measure
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    records = tmp_path / "memory-records"
    environment["REBUILD_MEMORY_RECORDS"] = str(records)
    environment.update(
        REBUILD_MEASURE_MEMORY=str(int(measure)), REBUILD_MEMORY_SYSTEM="x86_64-linux"
    )
    request = write_prepared_request(tmp_path)
    prepared = json.loads(request.read_text())
    prepared.update(
        public_reference="git+file:///source?rev=immutable",
        public_path=prepared["sources"][0],
    )
    request.write_text(json.dumps(prepared))
    completed = run_staged(environment, "switch", request)
    assert completed.returncode == 0, completed.stderr
    recorded = [json.loads(line) for line in records.read_text().splitlines()]
    phases = [record["phase"] for record in recorded if "phase" in record]
    assert len(phases) == 5 + 5 * measure
    assert [phase for phase in phases if not phase.startswith("component_")] == [
        "source_retention",
        "evaluation",
        "realization",
        "profile_update",
        "activation",
    ]
    assert (
        sum("eval" in event["arguments"] for event in read_events(tmp_path))
        == 1 + 5 * measure
    )
