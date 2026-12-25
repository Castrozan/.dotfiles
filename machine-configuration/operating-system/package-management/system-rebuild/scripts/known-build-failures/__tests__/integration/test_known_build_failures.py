import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

GUARD = Path(__file__).resolve().parents[2] / "known_build_failures.py"
DOWNLOAD_ATTRIBUTES = (
    'outputHashMode = "flat"; outputHashAlgo = "sha256"; outputHash = "'
    + "0" * 64
    + '";'
)

pytestmark = pytest.mark.skipif(
    shutil.which("nix-store") is None, reason="needs a Nix store"
)


def instantiate(script, attributes=""):
    expression = (
        f'derivation {{ name = "known-failure-{uuid.uuid4().hex}";'
        ' system = builtins.currentSystem; builder = "/bin/sh";'
        f' args = [ "-c" "{script}" ]; {attributes} }}'
    )
    completed = subprocess.run(
        ["nix-instantiate", "--expr", expression],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return completed.stdout.strip()


def build(memory, derivation):
    return subprocess.run(
        [
            sys.executable,
            str(GUARD),
            str(memory),
            derivation,
            "nix-store",
            "--realise",
            derivation,
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_a_failed_recipe_is_built_once_until_it_changes(tmp_path):
    memory = tmp_path / "failures"
    broken = instantiate("exit 7")

    first = build(memory, broken)
    second = build(memory, broken)
    fixed = build(memory, instantiate("echo fixed > $out"))

    assert first.returncode != 0
    assert f"building '{broken}'" in first.stderr
    assert second.returncode == 1
    assert "building '" not in second.stderr
    assert f"nix log {broken}" in second.stderr
    assert fixed.returncode == 0
    assert list(memory.iterdir()) == []


@pytest.mark.parametrize(
    ("script", "attributes"),
    [
        ("exit 7", DOWNLOAD_ATTRIBUTES),
        ("echo 'process did not exit successfully (signal: 9, SIGKILL)'; exit 101", ""),
    ],
    ids=["download", "out of memory"],
)
def test_a_failure_the_recipe_did_not_cause_is_tried_again(
    tmp_path, script, attributes
):
    memory = tmp_path / "failures"
    derivation = instantiate(script, attributes)

    build(memory, derivation)
    second = build(memory, derivation)

    assert f"building '{derivation}'" in second.stderr
