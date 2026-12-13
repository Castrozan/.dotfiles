import subprocess

import pytest

from staged_rebuild_support import (
    SCRIPTS,
    SYSTEM_PATH,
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


@pytest.mark.parametrize("action", ["switch", "boot"])
def test_staged_clients_exit_before_realization_and_use_native_activation(
    managed_rebuild_environment, tmp_path, action
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    request = write_prepared_request(tmp_path, action, ["--option", "cores", "2"])
    completed = run_staged(environment, action, request)
    assert completed.returncode == 0, completed.stderr
    events = [
        event
        for event in read_events(tmp_path)
        if "--realise" not in event["arguments"]
        or event["arguments"][event["arguments"].index("--realise") + 1].endswith(
            ".drv"
        )
    ]
    assert len(events) == 2
    assert "eval" in events[0]["arguments"]
    assert "--realise" in events[1]["arguments"]
    assert events[0]["pid"] != events[1]["pid"]
    assert all(event["gc"] == ["2147483648", None] for event in events)
    assert "--offline" in events[0]["arguments"]
    assert "allow-import-from-derivation" not in events[0]["arguments"]
    activation = read_events(tmp_path, "native-events")
    assert [event["phase"] for event in activation] == ["profile", "activate"]
    assert activation[1]["action"] == action
    assert activation[1]["system"] == SYSTEM_PATH
    assert read_events(tmp_path, "systemctl-events") == [
        ["start", "--no-block", "nix-free-space-garbage-collection.service"]
    ]
    assert "phase=evaluation" in completed.stderr
    assert "phase=realization" in completed.stderr
    assert "phase=activation" in completed.stderr
    assert "peak_rss_kib=" in completed.stderr
    assert "--store-path" not in completed.stdout + completed.stderr


@pytest.mark.parametrize("failed_phase", ["EVAL", "REALISE", "PROFILE", "ACTIVATION"])
def test_failed_phase_preserves_status_and_stops_later_phases(
    managed_rebuild_environment, tmp_path, failed_phase
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    environment[f"TEST_{failed_phase}_FAILURE"] = "42"
    completed = run_staged(environment, "switch", write_prepared_request(tmp_path))
    assert completed.returncode == 42, completed.stderr
    assert not read_events(tmp_path, "systemctl-events")
    expected = ["profile"] if failed_phase == "ACTIVATION" else []
    assert [
        event["phase"] for event in read_events(tmp_path, "native-events")
    ] == expected
    if failed_phase in ("EVAL", "REALISE"):
        assert len(read_events(tmp_path)) == (2 if failed_phase == "EVAL" else 3)
