import json
import subprocess
from pathlib import Path

AGE_IDENTITY_PATH = Path.home() / ".ssh" / "id_ed25519"
DECRYPT_TIMEOUT_SECONDS = 60

BUNDLE_PATH = Path("infrastructure/lucaszanoni-web-production-github-secrets.age")
INGEST_PRODUCER_PATH = Path("credentials/usage-reporting/ingest-producer-secret.age")
CONNECTOR_HOST_NAMES = ("chise", "kira", "rin")
CONNECTOR_FIELD_NAMES = ("AccountTag", "TunnelID", "TunnelSecret")

PASSTHROUGH_GITHUB_NAMES = (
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
TERRAFORM_VARIABLES_GITHUB_NAME = "PRODUCTION_TERRAFORM_VARIABLES"
DEPLOY_FLAG_TERRAFORM_NAMES = (
    "enable_dotcom_canonical",
    "enable_kira_session_tunnel",
    "enable_rin_session_tunnel",
)


class SecretAssemblyError(Exception):
    pass


def connector_path(host_name: str) -> Path:
    return Path(f"infrastructure/{host_name}-session-connector-credentials.age")


def decrypt_file(age_binary: str, encrypted_file: Path) -> str:
    completed = subprocess.run(
        [age_binary, "-d", "-i", str(AGE_IDENTITY_PATH), str(encrypted_file)],
        capture_output=True,
        text=True,
        timeout=DECRYPT_TIMEOUT_SECONDS,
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


def require_typed_value(values: dict, key: str, origin: str, expected_type: type):
    value = require_value(values, key, origin)
    if not isinstance(value, expected_type):
        raise SecretAssemblyError(f"key {key} in {origin} is not a {expected_type}")
    return value


def read_connector_credentials(
    age_binary: str, secrets_directory: Path
) -> dict[str, dict[str, str]]:
    connector_credentials = {}
    for host_name in CONNECTOR_HOST_NAMES:
        encrypted_file = secrets_directory / connector_path(host_name)
        decoded = decrypt_json_object(age_binary, encrypted_file)
        connector_credentials[host_name] = {
            field_name: require_typed_value(
                decoded, field_name, str(encrypted_file), str
            )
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


def read_ingest_producer_value(age_binary: str, secrets_directory: Path) -> str:
    encrypted_file = secrets_directory / INGEST_PRODUCER_PATH
    ingest_producer_value = decrypt_file(age_binary, encrypted_file).strip()
    if not ingest_producer_value:
        raise SecretAssemblyError(f"empty INGEST_PRODUCER_SECRET in {encrypted_file}")
    return ingest_producer_value


def assemble_github_secrets(age_binary: str, secrets_directory: Path) -> dict[str, str]:
    bundle_origin = str(secrets_directory / BUNDLE_PATH)
    bundle = decrypt_json_object(age_binary, secrets_directory / BUNDLE_PATH)
    bundle_secrets = require_typed_value(bundle, "secrets", bundle_origin, dict)
    bundle_terraform_variables = require_typed_value(
        bundle, "terraformVariables", bundle_origin, dict
    )
    github_secrets = {
        name: require_typed_value(bundle_secrets, name, bundle_origin, str)
        for name in PASSTHROUGH_GITHUB_NAMES
    }
    terraform_variables = {
        name: require_value(bundle_terraform_variables, name, bundle_origin)
        for name in TERRAFORM_VARIABLE_NAMES
    }

    connector_credentials = read_connector_credentials(age_binary, secrets_directory)
    cloudflare_account_id = require_matching_account_tags(connector_credentials)
    tunnel_values = {
        host_name: connector_credentials[host_name]["TunnelSecret"]
        for host_name in CONNECTOR_HOST_NAMES
    }

    terraform_variables.update(
        cloudflare_account_id=cloudflare_account_id,
        google_sso_client_id=github_secrets["GOOGLE_SSO_CLIENT_ID"],
        google_sso_client_secret=github_secrets["GOOGLE_SSO_CLIENT_SECRET"],
        owner_account_email=github_secrets["OWNER_ACCOUNT_EMAIL"],
        **{
            f"{host_name}_session_tunnel_secret": tunnel_values[host_name]
            for host_name in CONNECTOR_HOST_NAMES
        },
    )
    github_secrets["CLOUDFLARE_ACCOUNT_ID"] = cloudflare_account_id
    for host_name in CONNECTOR_HOST_NAMES:
        github_secrets[f"{host_name.upper()}_SESSION_TUNNEL_SECRET"] = tunnel_values[
            host_name
        ]
    github_secrets["INGEST_PRODUCER_SECRET"] = read_ingest_producer_value(
        age_binary, secrets_directory
    )
    github_secrets[TERRAFORM_VARIABLES_GITHUB_NAME] = json.dumps(
        terraform_variables, separators=(",", ":")
    )
    return github_secrets


def deploy_flag_variables(github_secrets: dict[str, str]) -> dict[str, str]:
    terraform_variables = json.loads(github_secrets[TERRAFORM_VARIABLES_GITHUB_NAME])
    deploy_flags = {}
    for name in DEPLOY_FLAG_TERRAFORM_NAMES:
        if not isinstance(terraform_variables[name], bool):
            raise SecretAssemblyError(f"terraform variable {name} is not a boolean")
        deploy_flags[name.upper()] = json.dumps(terraform_variables[name])
    return deploy_flags
