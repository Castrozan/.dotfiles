import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

SSH_SHORTHAND = re.compile(r"^(?P<user_and_host>[^/:]+@[^/:]+):(?P<path>[^/].*)$")


def git(directory, *arguments):
    return subprocess.run(
        ["git", "-C", str(directory), *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=True,
    ).stdout.strip()


def address_nix_requests(address):
    shorthand = SSH_SHORTHAND.match(address)
    if not shorthand:
        return address
    return f"ssh://{shorthand['user_and_host']}/{shorthand['path']}"


def checked_out_submodules(checkout):
    listing = git(
        checkout, "config", "--file", ".gitmodules", "--get-regexp", r"\.path$"
    )
    for line in listing.splitlines():
        key, path = line.split(" ", 1)
        address = git(
            checkout,
            "config",
            "--file",
            ".gitmodules",
            f"{key.removesuffix('.path')}.url",
        )
        yield path, address


def repository_holding_pinned_commit(checkout, path):
    submodule = Path(checkout) / path
    if not (submodule / ".git").exists():
        return None
    pinned_commit = git(checkout, "rev-parse", f"HEAD:{path}")
    try:
        branch = git(
            submodule, "for-each-ref", "--count=1", "--contains", pinned_commit
        )
        shallow = git(submodule, "rev-parse", "--is-shallow-repository")
    except subprocess.CalledProcessError:
        return None
    if not branch or shallow == "true":
        return None
    return git(submodule, "rev-parse", "--path-format=absolute", "--git-common-dir")


def git_settings_reading_submodules_locally(checkout):
    settings = {}
    for path, address in checked_out_submodules(checkout):
        repository = repository_holding_pinned_commit(checkout, path)
        if repository:
            settings[f"url.{repository}.insteadOf"] = address_nix_requests(address)
    return settings


def environment_with_git_settings(settings):
    first_free_position = int(os.environ.get("GIT_CONFIG_COUNT", "0"))
    environment = dict(os.environ)
    for position, (key, value) in enumerate(settings.items(), first_free_position):
        environment[f"GIT_CONFIG_KEY_{position}"] = key
        environment[f"GIT_CONFIG_VALUE_{position}"] = value
    environment["GIT_CONFIG_COUNT"] = str(first_free_position + len(settings))
    return environment


def main():
    flake_reference, *command = sys.argv[1:]
    checkout = unquote(urlsplit(flake_reference).path)
    try:
        settings = git_settings_reading_submodules_locally(checkout)
    except (OSError, subprocess.CalledProcessError):
        settings = {}
    os.execvpe(command[0], command, environment_with_git_settings(settings))


if __name__ == "__main__":
    main()
