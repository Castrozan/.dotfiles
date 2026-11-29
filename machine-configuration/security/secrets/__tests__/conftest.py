import sys
from pathlib import Path

SECRETS_SCRIPTS_DIRECTORY = Path(__file__).parent.parent / "scripts"
LUCASZANONI_WEB_PRODUCTION_SECRETS_DIRECTORY = (
    SECRETS_SCRIPTS_DIRECTORY / "lucaszanoni_web_production_secrets"
)

sys.path.insert(0, str(SECRETS_SCRIPTS_DIRECTORY))
sys.path.insert(0, str(LUCASZANONI_WEB_PRODUCTION_SECRETS_DIRECTORY))
