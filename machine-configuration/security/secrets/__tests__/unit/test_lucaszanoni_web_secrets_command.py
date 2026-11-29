import json
import subprocess
import sys
from pathlib import Path

from lucaszanoni_web_secret_assembly import (
    BUNDLE_PATH,
    CONNECTOR_HOST_NAMES,
    INGEST_PRODUCER_PATH,
    connector_path,
)
from lucaszanoni_web_secrets_command import main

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


def agenix_plaintexts(secrets_directory):
    return {
        secrets_directory / BUNDLE_PATH: json.dumps(
            {"secrets": PASSTHROUGH_VALUES, "terraformVariables": TERRAFORM_VARIABLES}
        ),
        secrets_directory / INGEST_PRODUCER_PATH: f"  {INGEST_PRODUCER_VALUE}\n",
        **{
            secrets_directory / connector_path(host_name): json.dumps(
                {
                    "AccountTag": ACCOUNT_TAG,
                    "TunnelID": f"{host_name}-tunnel-id",
                    "TunnelSecret": tunnel_value(host_name),
                }
            )
            for host_name in CONNECTOR_HOST_NAMES
        },
    }


def test_push_publishes_the_assembled_secret_set_to_production_through_stdin(
    monkeypatch, tmp_path
):
    plaintexts = agenix_plaintexts(tmp_path)
    github_calls = []

    def fake_run(command, **keyword_arguments):
        if command[0] == "age":
            return subprocess.CompletedProcess(
                command, 0, stdout=plaintexts[Path(command[-1])], stderr=""
            )
        github_calls.append((command, keyword_arguments["input"]))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(
        sys,
        "argv",
        ["lucaszanoni-web-production-secrets", "--age-binary", "age"]
        + ["--github-binary", "gh", "--secrets-directory", str(tmp_path), "push"],
    )

    assert main() == 0

    production_scope = ["--repo", "Castrozan/lucaszanoni-web", "--env", "production"]
    published = {"secret": {}, "variable": {}}
    for command, value in github_calls:
        assert command[0] == "gh" and command[2] == "set"
        assert command[4:] == production_scope
        published[command[1]][command[3]] = value
    assert published.pop("variable") == {
        "ENABLE_DOTCOM_CANONICAL": "false",
        "ENABLE_KIRA_SESSION_TUNNEL": "true",
        "ENABLE_RIN_SESSION_TUNNEL": "false",
    }
    published = published["secret"]
    terraform_variables = json.loads(published.pop("PRODUCTION_TERRAFORM_VARIABLES"))
    tunnel_names = {
        host_name: f"{host_name.upper()}_SESSION_TUNNEL_SECRET"
        for host_name in CONNECTOR_HOST_NAMES
    }
    assert published == {
        **PASSTHROUGH_VALUES,
        "CLOUDFLARE_ACCOUNT_ID": ACCOUNT_TAG,
        **{name: tunnel_value(host) for host, name in tunnel_names.items()},
        "INGEST_PRODUCER_SECRET": INGEST_PRODUCER_VALUE,
    }
    assert terraform_variables == {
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
