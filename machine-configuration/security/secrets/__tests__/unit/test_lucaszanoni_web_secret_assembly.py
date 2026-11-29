import json
import subprocess
from pathlib import Path

import lucaszanoni_web_secret_assembly as assembly
import pytest
from lucaszanoni_web_secret_assembly import (
    BUNDLE_PATH,
    CONNECTOR_FIELD_NAMES,
    CONNECTOR_HOST_NAMES,
    INGEST_PRODUCER_PATH,
    SecretAssemblyError,
    assemble_github_secrets,
    connector_path,
)

ACCOUNT_TAG = "account-tag-value"
PASSTHROUGH_VALUES = {
    "CLOUDFLARE_API_TOKEN": "api-token-value",
    "CLOUDFLARE_SITE_DEPLOY_TOKEN": "deploy-token-value",
    "GOOGLE_SSO_CLIENT_ID": "sso-client-id-value",
    "GOOGLE_SSO_CLIENT_SECRET": "sso-client-credential-value",
    "OWNER_ACCOUNT_EMAIL": "owner@example.test",
    "COCKPIT_WORKSPACE_MACHINES": "machines-value",
    "ARR_STACK_TAILNET_HOST": "arr-host-value",
    "EDGE_SHARED_SECRET_VALUE": "edge-shared-value",
}
TERRAFORM_VARIABLES = {
    "enable_cloudflare_edge": True,
    "enable_dotcom_canonical": False,
    "enable_chise_session_tunnel": True,
    "enable_kira_session_tunnel": True,
    "enable_rin_session_tunnel": False,
    "shared_access_audience_email_allowlists": {"cockpit": ["a@example.test"]},
}
INGEST_PRODUCER_VALUE = "ingest-producer-value"


def tunnel_value(host_name):
    return f"{host_name}-tunnel-value"


def default_sources():
    return {
        "secrets": dict(PASSTHROUGH_VALUES),
        "terraformVariables": dict(TERRAFORM_VARIABLES),
        "connectors": {
            host_name: {
                "AccountTag": ACCOUNT_TAG,
                "TunnelID": f"{host_name}-tunnel-id",
                "TunnelSecret": tunnel_value(host_name),
            }
            for host_name in CONNECTOR_HOST_NAMES
        },
        "ingest": f"  {INGEST_PRODUCER_VALUE}\n",
    }


def install_fake_age(monkeypatch, secrets_directory, sources):
    plaintexts = {
        secrets_directory / BUNDLE_PATH: json.dumps(
            {
                "secrets": sources["secrets"],
                "terraformVariables": sources["terraformVariables"],
            }
        ),
        secrets_directory / INGEST_PRODUCER_PATH: sources["ingest"],
        **{
            secrets_directory / connector_path(host_name): json.dumps(credentials)
            for host_name, credentials in sources["connectors"].items()
        },
    }

    def fake_run(command, **keyword_arguments):
        assert command[1:3] == ["-d", "-i"]
        return subprocess.CompletedProcess(
            command, 0, stdout=plaintexts[Path(command[-1])], stderr=""
        )

    monkeypatch.setattr(assembly.subprocess, "run", fake_run)


def test_assembles_every_github_secret_from_its_agenix_source(monkeypatch, tmp_path):
    install_fake_age(monkeypatch, tmp_path, default_sources())

    github_secrets = assemble_github_secrets("age", tmp_path)
    github_secrets.pop("PRODUCTION_TERRAFORM_VARIABLES")

    assert github_secrets == {
        **PASSTHROUGH_VALUES,
        "CLOUDFLARE_ACCOUNT_ID": ACCOUNT_TAG,
        **{
            f"{host_name.upper()}_SESSION_TUNNEL_SECRET": tunnel_value(host_name)
            for host_name in CONNECTOR_HOST_NAMES
        },
        "INGEST_PRODUCER_SECRET": INGEST_PRODUCER_VALUE,
    }


def test_terraform_variables_are_compact_json_of_flags_and_derived_values(
    monkeypatch, tmp_path
):
    install_fake_age(monkeypatch, tmp_path, default_sources())

    rendered = assemble_github_secrets("age", tmp_path)[
        "PRODUCTION_TERRAFORM_VARIABLES"
    ]

    assert ", " not in rendered and ": " not in rendered
    assert json.loads(rendered) == {
        **TERRAFORM_VARIABLES,
        "cloudflare_account_id": ACCOUNT_TAG,
        "google_sso_client_id": PASSTHROUGH_VALUES["GOOGLE_SSO_CLIENT_ID"],
        "google_sso_client_secret": PASSTHROUGH_VALUES["GOOGLE_SSO_CLIENT_SECRET"],
        "owner_account_email": PASSTHROUGH_VALUES["OWNER_ACCOUNT_EMAIL"],
        **{
            f"{host_name}_session_tunnel_secret": tunnel_value(host_name)
            for host_name in CONNECTOR_HOST_NAMES
        },
    }


def test_connector_account_tag_mismatch_fails_naming_only_the_host(
    monkeypatch, tmp_path
):
    for mismatching_host in ("kira", "rin"):
        sources = default_sources()
        sources["connectors"][mismatching_host]["AccountTag"] = "other-account-tag"
        install_fake_age(monkeypatch, tmp_path, sources)

        with pytest.raises(SecretAssemblyError) as raised:
            assemble_github_secrets("age", tmp_path)

        message = str(raised.value)
        assert mismatching_host in message
        assert "other-account-tag" not in message and ACCOUNT_TAG not in message


def broken_source_cases():
    for name in PASSTHROUGH_VALUES:
        yield name, lambda sources, name=name: sources["secrets"].pop(name)
        yield name, lambda sources, name=name: sources["secrets"].update({name: ""})
    for name in TERRAFORM_VARIABLES:
        yield name, lambda sources, name=name: sources["terraformVariables"].pop(name)
    for host_name in CONNECTOR_HOST_NAMES:
        for field in CONNECTOR_FIELD_NAMES:
            yield (
                field,
                lambda sources, host=host_name, field=field: sources["connectors"][
                    host
                ].pop(field),
            )
            yield (
                field,
                lambda sources, host=host_name, field=field: sources["connectors"][
                    host
                ].update({field: ""}),
            )
    yield "INGEST_PRODUCER_SECRET", lambda sources: sources.update(ingest="  \n")


def test_every_missing_or_empty_required_value_fails_naming_only_its_key(
    monkeypatch, tmp_path
):
    plaintext_values = [
        *PASSTHROUGH_VALUES.values(),
        *(tunnel_value(host_name) for host_name in CONNECTOR_HOST_NAMES),
        INGEST_PRODUCER_VALUE,
    ]
    for expected_key, break_source in broken_source_cases():
        sources = default_sources()
        break_source(sources)
        install_fake_age(monkeypatch, tmp_path, sources)

        with pytest.raises(SecretAssemblyError) as raised:
            assemble_github_secrets("age", tmp_path)

        message = str(raised.value)
        assert expected_key in message
        assert not any(value in message for value in plaintext_values)


def test_decrypt_failure_names_the_file_without_age_stderr(monkeypatch, tmp_path):
    monkeypatch.setattr(
        assembly.subprocess,
        "run",
        lambda command, **keyword_arguments: subprocess.CompletedProcess(
            command, 1, stdout="", stderr="leaky-detail"
        ),
    )

    with pytest.raises(SecretAssemblyError) as raised:
        assemble_github_secrets("age", tmp_path)

    assert BUNDLE_PATH.name in str(raised.value)
    assert "leaky-detail" not in str(raised.value)
