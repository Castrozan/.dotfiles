import subprocess

import pytest

from staged_rebuild_support import (
    SCRIPTS,
    build_staged_environment,
    read_events,
    write_prepared_request,
)


@pytest.mark.parametrize(
    "failed_phase", [None, "EVAL", "REALISE", "PROFILE", "ACTIVATION"]
)
def test_collection_is_requested_only_after_success(
    managed_rebuild_environment, tmp_path, failed_phase
):
    environment = build_staged_environment(managed_rebuild_environment, tmp_path)
    if failed_phase:
        environment[f"TEST_{failed_phase}_FAILURE"] = "42"
    result = subprocess.run(
        [
            str(SCRIPTS / "staged-rebuild"),
            "switch",
            str(write_prepared_request(tmp_path)),
        ],
        env=environment,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == (42 if failed_phase else 0), result.stderr
    assert read_events(tmp_path, "systemctl-events") == (
        []
        if failed_phase
        else [["start", "--no-block", "nix-free-space-garbage-collection.service"]]
    )
