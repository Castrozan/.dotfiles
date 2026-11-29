import json
import subprocess
import sys
from pathlib import Path

import lucaszanoni_web_production_secrets as module
import pytest
from lucaszanoni_web_production_secrets import (
    SecretAssemblyError,
    SecretSources,
    assemble_github_secrets,
    main,
    push_github_secrets,
)

ACCOUNT_TAG = "account-tag-value"
PASSTHROUGH_VALUES = {
    "CLOUDFLARE_API_TOKEN": "api-token-value",
    "CLOUDFLARE_SITE_DEPLOY_TOKEN": "deploy-token-value",
    "GOOGLE_SSO_CLIENT_ID": "sso-client-id-value",
    "GOOGLE_SSO_CLIENT_SECRET": "sso-client-secret-value",
    "OWNER_ACCOUNT_EMAIL": "owner@example.test",
    "COCKPIT_WORKSPACE_MACHINES": "machines-value",
    "ARR_STACK_TAILNET_HOST": "arr-host-value",
    "EDGE_SHARED_SECRET_VALUE": "edge-secret-value",
}
TERRAFORM_VARIABLES = {
    "enable_cloudflare_edge": True,
    "enable_dotcom_canonical": False,
    "enable_chise_session_tunnel": True,
    "enable_kira_session_tunnel": True,
    "enable_rin_session_tunnel": False,
    "shared_access_audience_email_allowlists": {"cockpit": ["a@example.test"]},
}
INGEST_PRODUCER_SECRET = "ingest-secret-value"
EXPECTED_GITHUB_SECRET_NAMES = {
    *PASSTHROUGH_VALUES,
    "CLOUDFLARE_ACCOUNT_ID",
    "CHISE_SESSION_TUNNEL_SECRET",
    "KIRA_SESSION_TUNNEL_SECRET",
    "RIN_SESSION_TUNNEL_SECRET",
    "INGEST_PRODUCER_SECRET",
    "PRODUCTION_TERRAFORM_VARIABLES",
}


def connector_credentials(host_name, account_tag=ACCOUNT_TAG):
    return {
        "AccountTag": account_tag,
        "TunnelID": f"{host_name}-tunnel-id",
        "TunnelSecret": f"{host_name}-tunnel-secret",
    }


def default_plaintexts(tmp_path):
    return {
        tmp_path / "bundle.age": json.dumps(
            {
                "secrets": dict(PASSTHROUGH_VALUES),
                "terraformVariables": dict(TERRAFORM_VARIABLES),
            }
        ),
        tmp_path / "chise.age": json.dumps(connector_credentials("chise")),
        tmp_path / "kira.age": json.dumps(connector_credentials("kira")),
        tmp_path / "rin.age": json.dumps(connector_credentials("rin")),
        tmp_path / "ingest.age": f"  {INGEST_PRODUCER_SECRET}\n",
    }


@pytest.fixture
def sources(tmp_path):
    return SecretSources(
        age_binary="age",
        github_binary="gh",
        bundle_file=tmp_path / "bundle.age",
        connector_files={
            "chise": tmp_path / "chise.age",
            "kira": tmp_path / "kira.age",
            "rin": tmp_path / "rin.age",
        },
        ingest_producer_file=tmp_path / "ingest.age",
    )


@pytest.fixture
def plaintexts(tmp_path, monkeypatch):
    decryptable = default_plaintexts(tmp_path)

    def fake_run(command, **keyword_arguments):
        assert command[0] == "age"
        assert command[1:3] == ["-d", "-i"]
        return subprocess.CompletedProcess(
            command, 0, stdout=decryptable[Path(command[-1])], stderr=""
        )

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    return decryptable


def test_assembles_every_listed_github_secret(sources, plaintexts):
    github_secrets = assemble_github_secrets(sources)

    assert set(github_secrets) == EXPECTED_GITHUB_SECRET_NAMES
    assert len(github_secrets) == 14
    for name, value in PASSTHROUGH_VALUES.items():
        assert github_secrets[name] == value
    assert github_secrets["CLOUDFLARE_ACCOUNT_ID"] == ACCOUNT_TAG
    assert github_secrets["CHISE_SESSION_TUNNEL_SECRET"] == "chise-tunnel-secret"
    assert github_secrets["KIRA_SESSION_TUNNEL_SECRET"] == "kira-tunnel-secret"
    assert github_secrets["RIN_SESSION_TUNNEL_SECRET"] == "rin-tunnel-secret"
    assert github_secrets["INGEST_PRODUCER_SECRET"] == INGEST_PRODUCER_SECRET


def test_terraform_variables_are_compact_json_with_thirteen_keys(sources, plaintexts):
    rendered = assemble_github_secrets(sources)["PRODUCTION_TERRAFORM_VARIABLES"]

    assert ", " not in rendered and ": " not in rendered
    assert json.loads(rendered) == {
        **TERRAFORM_VARIABLES,
        "cloudflare_account_id": ACCOUNT_TAG,
        "google_sso_client_id": "sso-client-id-value",
        "google_sso_client_secret": "sso-client-secret-value",
        "chise_session_tunnel_secret": "chise-tunnel-secret",
        "kira_session_tunnel_secret": "kira-tunnel-secret",
        "rin_session_tunnel_secret": "rin-tunnel-secret",
        "owner_account_email": "owner@example.test",
    }
    assert len(json.loads(rendered)) == 13


@pytest.mark.parametrize("mismatching_host", ["kira", "rin"])
def test_account_tag_mismatch_fails(sources, plaintexts, tmp_path, mismatching_host):
    plaintexts[tmp_path / f"{mismatching_host}.age"] = json.dumps(
        connector_credentials(mismatching_host, account_tag="other-account-tag")
    )

    with pytest.raises(SecretAssemblyError) as raised:
        assemble_github_secrets(sources)

    assert mismatching_host in str(raised.value)
    assert "other-account-tag" not in str(raised.value)
    assert ACCOUNT_TAG not in str(raised.value)


@pytest.mark.parametrize("broken_value", [None, ""])
@pytest.mark.parametrize("secret_name", sorted(PASSTHROUGH_VALUES))
def test_missing_or_empty_bundle_secret_fails_naming_key_only(
    sources, plaintexts, tmp_path, secret_name, broken_value
):
    secrets = dict(PASSTHROUGH_VALUES)
    if broken_value is None:
        del secrets[secret_name]
    else:
        secrets[secret_name] = broken_value
    plaintexts[tmp_path / "bundle.age"] = json.dumps(
        {"secrets": secrets, "terraformVariables": TERRAFORM_VARIABLES}
    )

    with pytest.raises(SecretAssemblyError) as raised:
        assemble_github_secrets(sources)

    assert secret_name in str(raised.value)
    for value in PASSTHROUGH_VALUES.values():
        assert value not in str(raised.value)


@pytest.mark.parametrize("variable_name", sorted(TERRAFORM_VARIABLES))
def test_missing_terraform_variable_fails_naming_key(
    sources, plaintexts, tmp_path, variable_name
):
    terraform_variables = dict(TERRAFORM_VARIABLES)
    del terraform_variables[variable_name]
    plaintexts[tmp_path / "bundle.age"] = json.dumps(
        {
            "secrets": PASSTHROUGH_VALUES,
            "terraformVariables": terraform_variables,
        }
    )

    with pytest.raises(SecretAssemblyError, match=variable_name):
        assemble_github_secrets(sources)


@pytest.mark.parametrize("field_name", ["AccountTag", "TunnelID", "TunnelSecret"])
@pytest.mark.parametrize("broken_value", [None, ""])
def test_missing_or_empty_connector_field_fails_naming_key_only(
    sources, plaintexts, tmp_path, field_name, broken_value
):
    credentials = connector_credentials("kira")
    if broken_value is None:
        del credentials[field_name]
    else:
        credentials[field_name] = broken_value
    plaintexts[tmp_path / "kira.age"] = json.dumps(credentials)

    with pytest.raises(SecretAssemblyError) as raised:
        assemble_github_secrets(sources)

    assert field_name in str(raised.value)
    assert "kira-tunnel-secret" not in str(raised.value)


def test_empty_ingest_producer_secret_fails_naming_key(sources, plaintexts, tmp_path):
    plaintexts[tmp_path / "ingest.age"] = "  \n"

    with pytest.raises(SecretAssemblyError, match="INGEST_PRODUCER_SECRET"):
        assemble_github_secrets(sources)


def test_decrypt_failure_names_file_without_stderr(sources, monkeypatch):
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **keyword_arguments: subprocess.CompletedProcess(
            command, 1, stdout="", stderr="leaky-detail"
        ),
    )

    with pytest.raises(SecretAssemblyError) as raised:
        assemble_github_secrets(sources)

    assert "bundle.age" in str(raised.value)
    assert "leaky-detail" not in str(raised.value)


def test_push_sends_values_only_through_stdin_to_production_environment(monkeypatch):
    github_secrets = {"FIRST_SECRET": "first-value", "SECOND_SECRET": "second-value"}
    recorded_calls = []

    def fake_run(command, **keyword_arguments):
        recorded_calls.append((command, keyword_arguments))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(module.subprocess, "run", fake_run)

    exit_code = push_github_secrets("gh", github_secrets)

    assert exit_code == 0
    assert [call[0][3] for call in recorded_calls] == list(github_secrets)
    for (command, keyword_arguments), (name, value) in zip(
        recorded_calls, github_secrets.items()
    ):
        assert command == [
            "gh",
            "secret",
            "set",
            name,
            "--repo",
            "Castrozan/lucaszanoni-web",
            "--env",
            "production",
        ]
        assert keyword_arguments["input"] == value
        assert not any(value in argument for argument in command)
        assert "env" not in keyword_arguments


def test_push_prints_each_name_and_stops_on_first_failure(monkeypatch, capsys):
    github_secrets = {"FIRST": "one", "SECOND": "two", "THIRD": "three"}
    attempted_names = []

    def fake_run(command, **keyword_arguments):
        attempted_names.append(command[3])
        return subprocess.CompletedProcess(command, 1 if command[3] == "SECOND" else 0)

    monkeypatch.setattr(module.subprocess, "run", fake_run)

    exit_code = push_github_secrets("gh", github_secrets)

    assert exit_code != 0
    assert attempted_names == ["FIRST", "SECOND"]
    captured = capsys.readouterr()
    assert "FIRST" in captured.out
    assert "SECOND" not in captured.out
    assert "SECOND" in captured.err
    assert "two" not in captured.out + captured.err


def run_main(monkeypatch, tmp_path, subcommand):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "lucaszanoni-web-production-secrets",
            "--age-binary",
            "age",
            "--github-binary",
            "gh",
            "--bundle-file",
            str(tmp_path / "bundle.age"),
            "--chise-connector-file",
            str(tmp_path / "chise.age"),
            "--kira-connector-file",
            str(tmp_path / "kira.age"),
            "--rin-connector-file",
            str(tmp_path / "rin.age"),
            "--ingest-producer-file",
            str(tmp_path / "ingest.age"),
            subcommand,
        ],
    )
    return main()


def test_terraform_variables_subcommand_prints_json(
    monkeypatch, plaintexts, tmp_path, capsys
):
    exit_code = run_main(monkeypatch, tmp_path, "terraform-variables")

    assert exit_code == 0
    printed = json.loads(capsys.readouterr().out)
    assert len(printed) == 13
    assert printed["cloudflare_account_id"] == ACCOUNT_TAG


def test_assembly_failure_exits_non_zero_without_pushing(
    monkeypatch, plaintexts, tmp_path, capsys
):
    plaintexts[tmp_path / "rin.age"] = json.dumps(
        connector_credentials("rin", account_tag="other-account-tag")
    )

    exit_code = run_main(monkeypatch, tmp_path, "push")

    assert exit_code == 1
    assert "rin" in capsys.readouterr().err
