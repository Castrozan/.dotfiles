import argparse
import subprocess
import sys
from pathlib import Path

from lucaszanoni_web_secret_assembly import (
    TERRAFORM_VARIABLES_GITHUB_NAME,
    SecretAssemblyError,
    assemble_github_secrets,
)

GITHUB_REPOSITORY = "Castrozan/lucaszanoni-web"
GITHUB_ENVIRONMENT = "production"
GITHUB_TIMEOUT_SECONDS = 60


def push_github_secrets(github_binary: str, github_secrets: dict[str, str]) -> int:
    scope_arguments = ["--repo", GITHUB_REPOSITORY, "--env", GITHUB_ENVIRONMENT]
    for name, value in github_secrets.items():
        completed = subprocess.run(
            [github_binary, "secret", "set", name, *scope_arguments],
            input=value,
            text=True,
            timeout=GITHUB_TIMEOUT_SECONDS,
        )
        if completed.returncode != 0:
            print(f"failed to set {name}", file=sys.stderr)
            return completed.returncode
        print(f"set {name}")
    return 0


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lucaszanoni-web-production-secrets")
    parser.add_argument("--age-binary", required=True)
    parser.add_argument("--github-binary", required=True)
    parser.add_argument("--secrets-directory", required=True, type=Path)
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("terraform-variables")
    subcommands.add_parser("push")
    return parser


def main() -> int:
    arguments = build_argument_parser().parse_args()
    try:
        github_secrets = assemble_github_secrets(
            arguments.age_binary, arguments.secrets_directory
        )
    except SecretAssemblyError as error:
        print(str(error), file=sys.stderr)
        return 1
    if arguments.command == "terraform-variables":
        print(github_secrets[TERRAFORM_VARIABLES_GITHUB_NAME])
        return 0
    return push_github_secrets(arguments.github_binary, github_secrets)


if __name__ == "__main__":
    raise SystemExit(main())
