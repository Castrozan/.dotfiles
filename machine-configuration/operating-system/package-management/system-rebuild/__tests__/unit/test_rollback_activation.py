import importlib
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts/rollback-activation"
ACTIVATOR = "/nix/store/activator/bin/activate"


@pytest.fixture
def rollback_activation(monkeypatch):
    monkeypatch.syspath_prepend(SCRIPTS)
    return importlib.import_module("rollback_activation")


def make_generation(directory, name, activatable=True):
    generation = directory / name
    generation.mkdir()
    if activatable:
        (generation / "deploy-rs-activate").touch()
    return generation


@pytest.mark.parametrize("action", ["switch", "boot"])
@pytest.mark.parametrize(
    "profile_state", ["absent", "legacy", "same_closure", "other_activatable"]
)
@pytest.mark.parametrize("closure_is_activatable", [True, False])
def test_rollback_is_armed_only_for_a_switch_over_another_restorable_generation(
    rollback_activation, tmp_path, action, profile_state, closure_is_activatable
):
    closure = make_generation(tmp_path, "closure", closure_is_activatable)
    profile = tmp_path / "profile"
    if profile_state == "legacy":
        profile.symlink_to(make_generation(tmp_path, "legacy", activatable=False))
    elif profile_state == "same_closure":
        profile.symlink_to(closure)
    elif profile_state == "other_activatable":
        profile.symlink_to(make_generation(tmp_path, "previous"))
    arguments = (ACTIVATOR, action, str(profile), str(closure))
    if not closure_is_activatable:
        with pytest.raises(ValueError):
            rollback_activation.activation_command(*arguments)
        return
    command = rollback_activation.activation_command(*arguments)
    assert command[:5] == [
        ACTIVATOR,
        "activate",
        str(closure),
        "--profile-path",
        str(profile),
    ]
    assert ("--boot" in command) is (action == "boot")
    assert ("--auto-rollback" in command) is (
        action == "switch" and profile_state == "other_activatable"
    )
