import importlib.util
import json
import plistlib
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

HERDREX_LOCATOR = "ssh://chise/srv/herdrex/rex.sock"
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


def test_pairs_split_at_the_first_equals_sign_and_malformed_pairs_stop_the_seeding(
    remote_host_seeder,
):
    assert remote_host_seeder.parse_remote_host("chise-herdr=ssh://chise/a=b") == (
        "chise-herdr",
        "ssh://chise/a=b",
    )
    stub_defaults(remote_host_seeder, [])

    for malformed_pair in ["kira", "=ssh://kira", "kira="]:
        with pytest.raises(SystemExit):
            remote_host_seeder.seed_remote_hosts([malformed_pair])

    remote_host_seeder.subprocess.run.assert_not_called()


def test_only_hosts_missing_by_name_and_locator_are_appended_with_stable_identifiers(
    remote_host_seeder,
):
    stub_defaults(
        remote_host_seeder,
        [
            saved_record("Chise", ["ssh://elsewhere"]),
            saved_record("renamed", ["ssh://rin"]),
        ],
    )

    remote_host_seeder.seed_remote_hosts(
        [
            "kira=ssh://kira",
            "rin=ssh://rin",
            "chise=ssh://chise",
            f"chise-herdr={HERDREX_LOCATOR}",
        ]
    )

    records = written_records(remote_host_seeder)
    assert [(record["name"], record["locators"]) for record in records] == [
        ("Chise", ["ssh://elsewhere"]),
        ("renamed", ["ssh://rin"]),
        ("kira", ["ssh://kira"]),
        ("chise-herdr", [HERDREX_LOCATOR]),
    ]
    assert records[2]["id"] == KIRA_RECORD_IDENTIFIER_BEFORE_NAME_LOCATOR_PAIRS
