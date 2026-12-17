import importlib.util
import json
import plistlib
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

HERDREX_LOCATOR = "ssh://chise/home/zanoni/.local/state/herdrex/rex.sock"
KIRA_RECORD_IDENTIFIER_BEFORE_NAME_LOCATOR_PAIRS = (
    "CC33FC03-91C2-5272-B63C-289807DA283F"
)


@pytest.fixture
def remote_host_seeder(monkeypatch):
    source = (
        Path(__file__).parents[2] / "scripts" / "seed_rex_application_remote_hosts.py"
    )
    specification = importlib.util.spec_from_file_location(
        "seed_rex_application_remote_hosts", source
    )
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    monkeypatch.setattr(module.subprocess, "run", Mock())
    return module


def saved_record(name, locators):
    return {"id": f"saved-{name}", "locators": locators, "name": name}


def stub_defaults(remote_host_seeder, records):
    stored = json.dumps({"formatVersion": 1, "records": records})
    exported = plistlib.dumps({"RexSync.servers": stored})

    def run(arguments, **keyword_arguments):
        if arguments[1] == "export":
            return subprocess.CompletedProcess(arguments, 0, exported, b"")
        return subprocess.CompletedProcess(arguments, 0, b"", b"")

    remote_host_seeder.subprocess.run.side_effect = run


def written_records(remote_host_seeder):
    writes = [
        call.args[0]
        for call in remote_host_seeder.subprocess.run.call_args_list
        if call.args[0][1] == "write"
    ]
    assert len(writes) == 1
    return json.loads(bytes.fromhex(writes[0][-1]))["records"]


def test_pair_splits_at_the_first_equals_sign(remote_host_seeder):
    assert remote_host_seeder.parse_remote_host("chise-herdr=ssh://chise/a=b") == (
        "chise-herdr",
        "ssh://chise/a=b",
    )


@pytest.mark.parametrize("pair", ["kira", "=ssh://kira", "kira="])
def test_malformed_pair_stops_the_seeding(remote_host_seeder, pair):
    stub_defaults(remote_host_seeder, [])

    with pytest.raises(SystemExit):
        remote_host_seeder.seed_remote_hosts([pair])

    remote_host_seeder.subprocess.run.assert_not_called()


def test_new_hosts_are_appended_with_their_given_locators(remote_host_seeder):
    stub_defaults(remote_host_seeder, [saved_record("rin", ["ssh://rin"])])

    remote_host_seeder.seed_remote_hosts(
        ["kira=ssh://kira", f"chise-herdr={HERDREX_LOCATOR}"]
    )

    records = written_records(remote_host_seeder)
    assert [(record["name"], record["locators"]) for record in records] == [
        ("rin", ["ssh://rin"]),
        ("kira", ["ssh://kira"]),
        ("chise-herdr", [HERDREX_LOCATOR]),
    ]


def test_plain_host_record_identifier_is_unchanged_from_the_machine_name_scheme(
    remote_host_seeder,
):
    stub_defaults(remote_host_seeder, [])

    remote_host_seeder.seed_remote_hosts(["kira=ssh://kira"])

    assert (
        written_records(remote_host_seeder)[0]["id"]
        == KIRA_RECORD_IDENTIFIER_BEFORE_NAME_LOCATOR_PAIRS
    )


@pytest.mark.parametrize(
    "existing_record",
    [
        saved_record("Kira", ["ssh://elsewhere"]),
        saved_record("renamed", ["ssh://kira"]),
    ],
)
def test_host_already_saved_by_name_or_locator_is_not_duplicated(
    remote_host_seeder, existing_record
):
    stub_defaults(remote_host_seeder, [existing_record])

    remote_host_seeder.seed_remote_hosts(["kira=ssh://kira"])

    remote_host_seeder.subprocess.run.assert_called_once()


def test_only_the_missing_hosts_are_written(remote_host_seeder):
    stub_defaults(remote_host_seeder, [saved_record("kira", ["ssh://kira"])])

    remote_host_seeder.seed_remote_hosts(
        ["kira=ssh://kira", f"chise-herdr={HERDREX_LOCATOR}"]
    )

    assert [record["name"] for record in written_records(remote_host_seeder)] == [
        "kira",
        "chise-herdr",
    ]
