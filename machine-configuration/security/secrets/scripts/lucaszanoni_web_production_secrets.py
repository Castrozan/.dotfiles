import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

GITHUB_REPOSITORY = "Castrozan/lucaszanoni-web"
GITHUB_ENVIRONMENT = "production"
AGE_IDENTITY_PATH = Path.home() / ".ssh" / "id_ed25519"

PASSTHROUGH_SECRET_NAMES = (
    "CLOUDFLARE_API_TOKEN",
    "CLOUDFLARE_SITE_DEPLOY_TOKEN",
    "GOOGLE_SSO_CLIENT_ID",
    "GOOGLE_SSO_CLIENT_SECRET",
    "OWNER_ACCOUNT_EMAIL",
    "COCKPIT_WORKSPACE_MACHINES",
    "ARR_STACK_TAILNET_HOST",
    "EDGE_SHARED_SECRET_VALUE",
)
TERRAFORM_VARIABLE_NAMES = (
    "enable_cloudflare_edge",
    "enable_dotcom_canonical",
    "enable_chise_session_tunnel",
    "enable_kira_session_tunnel",
    "enable_rin_session_tunnel",
    "shared_access_audience_email_allowlists",
)
CONNECTOR_HOST_NAMES = ("chise", "kira", "rin")
CONNECTOR_FIELD_NAMES = ("AccountTag", "TunnelID", "TunnelSecret")
TERRAFORM_VARIABLES_SECRET_NAME = "PRODUCTION_TERRAFORM_VARIABLES"


class SecretAssemblyError(Exception):
    pass


@dataclass(frozen=True)
class SecretSources:
    age_binary: str
    github_binary: str
    bundle_file: Path
    connector_files: dict[str, Path]
    ingest_producer_file: Path


def decrypt_file(age_binary: str, encrypted_file: Path) -> str:
    completed = subprocess.run(
        [age_binary, "-d", "-i", str(AGE_IDENTITY_PATH), str(encrypted_file)],
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise SecretAssemblyError(f"age failed to decrypt {encrypted_file}")
    return completed.stdout


def decrypt_json_object(age_binary: str, encrypted_file: Path) -> dict:
    try:
        decoded = json.loads(decrypt_file(age_binary, encrypted_file))
    except json.JSONDecodeError:
        raise SecretAssemblyError(f"{encrypted_file} is not valid JSON") from None
    if not isinstance(decoded, dict):
        raise SecretAssemblyError(f"{encrypted_file} is not a JSON object")
    return decoded


def require_value(values: dict, key: str, origin: str):
    if key not in values:
        raise SecretAssemblyError(f"missing key {key} in {origin}")
    value = values[key]
    if isinstance(value, str) and not value:
        raise SecretAssemblyError(f"empty value for key {key} in {origin}")
    return value


def require_object(values: dict, key: str, origin: str) -> dict:
    value = require_value(values, key, origin)
    if not isinstance(value, dict):
        raise SecretAssemblyError(f"key {key} in {origin} is not an object")
    return value


def require_string(values: dict, key: str, origin: str) -> str:
    value = require_value(values, key, origin)
    if not isinstance(value, str):
        raise SecretAssemblyError(f"key {key} in {origin} is not a string")
    return value


def read_connector_credentials(sources: SecretSources) -> dict[str, dict[str, str]]:
    connector_credentials: dict[str, dict[str, str]] = {}
    for host_name in CONNECTOR_HOST_NAMES:
        encrypted_file = sources.connector_files[host_name]
        decoded = decrypt_json_object(sources.age_binary, encrypted_file)
        connector_credentials[host_name] = {
            field_name: require_string(decoded, field_name, str(encrypted_file))
            for field_name in CONNECTOR_FIELD_NAMES
        }
    return connector_credentials


def require_matching_account_tags(
    connector_credentials: dict[str, dict[str, str]],
) -> str:
    cloudflare_account_id = connector_credentials["chise"]["AccountTag"]
    for host_name in CONNECTOR_HOST_NAMES:
        if connector_credentials[host_name]["AccountTag"] != cloudflare_account_id:
            raise SecretAssemblyError(
                f"AccountTag of the {host_name} connector differs from the chise connector"
            )
    return cloudflare_account_id


def assemble_github_secrets(sources: SecretSources) -> dict[str, str]:
    bundle_origin = str(sources.bundle_file)
    bundle = decrypt_json_object(sources.age_binary, sources.bundle_file)
    bundle_secrets = require_object(bundle, "secrets", bundle_origin)
    bundle_terraform_variables = require_object(
        bundle, "terraformVariables", bundle_origin
    )

    github_secrets = {
        name: require_string(bundle_secrets, name, f"{bundle_origin} secrets")
        for name in PASSTHROUGH_SECRET_NAMES
    }
    terraform_variables = {
        name: require_value(
            bundle_terraform_variables, name, f"{bundle_origin} terraformVariables"
        )
        for name in TERRAFORM_VARIABLE_NAMES
    }

    connector_credentials = read_connector_credentials(sources)
    cloudflare_account_id = require_matching_account_tags(connector_credentials)
    tunnel_secrets = {
        host_name: connector_credentials[host_name]["TunnelSecret"]
        for host_name in CONNECTOR_HOST_NAMES
    }

    ingest_producer_secret = decrypt_file(
        sources.age_binary, sources.ingest_producer_file
    ).strip()
    if not ingest_producer_secret:
        raise SecretAssemblyError(
            f"empty value for INGEST_PRODUCER_SECRET in {sources.ingest_producer_file}"
        )

    terraform_variables.update(
        cloudflare_account_id=cloudflare_account_id,
        google_sso_client_id=github_secrets["GOOGLE_SSO_CLIENT_ID"],
        google_sso_client_secret=github_secrets["GOOGLE_SSO_CLIENT_SECRET"],
        chise_session_tunnel_secret=tunnel_secrets["chise"],
        kira_session_tunnel_secret=tunnel_secrets["kira"],
        rin_session_tunnel_secret=tunnel_secrets["rin"],
        owner_account_email=github_secrets["OWNER_ACCOUNT_EMAIL"],
    )

    github_secrets["CLOUDFLARE_ACCOUNT_ID"] = cloudflare_account_id
    for host_name in CONNECTOR_HOST_NAMES:
        github_secrets[f"{host_name.upper()}_SESSION_TUNNEL_SECRET"] = tunnel_secrets[
            host_name
        ]
    github_secrets["INGEST_PRODUCER_SECRET"] = ingest_producer_secret
    github_secrets[TERRAFORM_VARIABLES_SECRET_NAME] = json.dumps(
        terraform_variables, separators=(",", ":")
    )
    return github_secrets


def push_github_secrets(github_binary: str, github_secrets: dict[str, str]) -> int:
    for name, value in github_secrets.items():
        completed = subprocess.run(
            [
                github_binary,
                "secret",
                "set",
                name,
                "--repo",
                GITHUB_REPOSITORY,
                "--env",
                GITHUB_ENVIRONMENT,
            ],
            input=value,
            text=True,
        )
        if completed.returncode != 0:
            print(f"failed to set {name}", file=sys.stderr)
            return completed.returncode
        print(f"set {name}")
    return 0


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--age-binary", required=True)
    parser.add_argument("--github-binary", required=True)
    parser.add_argument("--bundle-file", required=True, type=Path)
    parser.add_argument("--chise-connector-file", required=True, type=Path)
    parser.add_argument("--kira-connector-file", required=True, type=Path)
    parser.add_argument("--rin-connector-file", required=True, type=Path)
    parser.add_argument("--ingest-producer-file", required=True, type=Path)
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("terraform-variables")
    subcommands.add_parser("push")
    return parser


def main() -> int:
    arguments = build_argument_parser().parse_args()
    sources = SecretSources(
        age_binary=arguments.age_binary,
        github_binary=arguments.github_binary,
        bundle_file=arguments.bundle_file,
        connector_files={
            "chise": arguments.chise_connector_file,
            "kira": arguments.kira_connector_file,
            "rin": arguments.rin_connector_file,
        },
        ingest_producer_file=arguments.ingest_producer_file,
    )
    try:
        github_secrets = assemble_github_secrets(sources)
    except SecretAssemblyError as error:
        print(str(error), file=sys.stderr)
        return 1
    if arguments.command == "terraform-variables":
        print(github_secrets[TERRAFORM_VARIABLES_SECRET_NAME])
        return 0
    return push_github_secrets(arguments.github_binary, github_secrets)


if __name__ == "__main__":
    raise SystemExit(main())
