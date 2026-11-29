import json
import subprocess
import sys

import lucaszanoni_web_secrets_command as command_module
from lucaszanoni_web_secret_assembly import SecretAssemblyError
from lucaszanoni_web_secrets_command import main, push_github_secrets


def record_github_calls(monkeypatch, failing_name=None):
    recorded_calls = []

    def fake_run(command, **keyword_arguments):
        recorded_calls.append((command, keyword_arguments))
        return subprocess.CompletedProcess(command, int(command[3] == failing_name))

    monkeypatch.setattr(command_module.subprocess, "run", fake_run)
    return recorded_calls


def test_push_sends_values_only_through_stdin_to_production_environment(
    monkeypatch,
):
    github_secrets = {"FIRST_NAME": "first-value", "SECOND_NAME": "second-value"}
    recorded_calls = record_github_calls(monkeypatch)

    assert push_github_secrets("gh", github_secrets) == 0

    assert [command for command, _ in recorded_calls] == [
        ["gh", "secret", "set", name, "--repo", "Castrozan/lucaszanoni-web"]
        + ["--env", "production"]
        for name in github_secrets
    ]
    assert [arguments["input"] for _, arguments in recorded_calls] == list(
        github_secrets.values()
    )


def test_push_stops_on_first_failure_without_printing_values(monkeypatch, capsys):
    github_secrets = {"FIRST": "one", "SECOND": "two", "THIRD": "three"}
    recorded_calls = record_github_calls(monkeypatch, failing_name="SECOND")

    assert push_github_secrets("gh", github_secrets) != 0

    assert [command[3] for command, _ in recorded_calls] == ["FIRST", "SECOND"]
    captured = capsys.readouterr()
    assert "set FIRST" in captured.out and "SECOND" not in captured.out
    assert "SECOND" in captured.err
    assert not any(
        value in captured.out + captured.err for value in github_secrets.values()
    )


def run_main(monkeypatch, subcommand):
    monkeypatch.setattr(
        sys,
        "argv",
        ["lucaszanoni-web-production-secrets", "--age-binary", "age"]
        + ["--github-binary", "gh", "--secrets-directory", "/secrets", subcommand],
    )
    return main()


def test_terraform_variables_subcommand_prints_only_that_json(monkeypatch, capsys):
    terraform_variables = json.dumps({"cloudflare_account_id": "account"})
    monkeypatch.setattr(
        command_module,
        "assemble_github_secrets",
        lambda age_binary, secrets_directory: {
            "PRODUCTION_TERRAFORM_VARIABLES": terraform_variables,
            "OTHER_NAME": "other-value",
        },
    )
    recorded_calls = record_github_calls(monkeypatch)

    assert run_main(monkeypatch, "terraform-variables") == 0

    assert capsys.readouterr().out.strip() == terraform_variables
    assert recorded_calls == []


def test_assembly_failure_exits_non_zero_without_pushing(monkeypatch, capsys):
    def failing_assembly(age_binary, secrets_directory):
        raise SecretAssemblyError("missing key RIN in bundle")

    monkeypatch.setattr(command_module, "assemble_github_secrets", failing_assembly)
    recorded_calls = record_github_calls(monkeypatch)

    assert run_main(monkeypatch, "push") == 1

    assert "missing key RIN" in capsys.readouterr().err
    assert recorded_calls == []
