import argparse
import json
import subprocess
import sys
import time

from .agent_multiplexers import AgentMultiplexers
from .status_file import write_agents

CYCLE_SECONDS = 5
NAME_PREFIX = "tui-"
NAME_LIMIT = 32
HC_TIMEOUT_SECONDS = 20


def mirror_name(agent):
    identifier = agent["terminal_id"].removeprefix("term_").rpartition(":")[2].lower()
    return (NAME_PREFIX + identifier)[:NAME_LIMIT]


def list_mirrors(hc_binary):
    try:
        completed = subprocess.run(
            [hc_binary, "ls", "--all", "--json"],
            capture_output=True,
            text=True,
            timeout=HC_TIMEOUT_SECONDS,
            check=False,
        )
        terminals = json.loads(completed.stdout)["terminals"]
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        return None
    return {
        terminal["name"]: terminal
        for terminal in terminals
        if terminal.get("name", "").startswith(NAME_PREFIX)
    }


def run_hc(hc_binary, arguments):
    try:
        subprocess.run(
            [hc_binary, *arguments],
            capture_output=True,
            timeout=HC_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass


def start_command(arguments, agent):
    working_directory = ["--cwd", agent["cwd"]] if agent.get("cwd") else []
    return [
        "run",
        "--bg",
        "--no-parent",
        "--no-notify",
        *working_directory,
        "--name",
        mirror_name(agent),
        "--label",
        "bridge=herdr-tui",
        "--label",
        "agent=" + str(agent.get("agent")),
        "--",
        "env",
        "PYTHONPATH=" + arguments.package_root,
        arguments.python,
        "-m",
        "herdr_core_bridge.mirror",
        "--herdr",
        arguments.herdr,
        "--rex",
        arguments.rex,
        "--status-file",
        arguments.status_file,
        agent["pane_id"],
    ]


def remove_finished(hc, mirrors):
    for name, terminal in mirrors.items():
        if terminal.get("state") == "finished":
            run_hc(hc, ["rm", name])


def start_missing(arguments, wanted, mirrors):
    for name, agent in wanted.items():
        existing = mirrors.get(name)
        if existing is None or existing.get("state") == "finished":
            run_hc(arguments.hc, start_command(arguments, agent))


def remove_unwanted(hc, wanted, mirrors):
    for name, terminal in mirrors.items():
        if name not in wanted and terminal.get("state") != "finished":
            run_hc(hc, ["kill", name])


def reconcile(arguments, agents, mirrors):
    wanted = {mirror_name(agent): agent for agent in agents}
    remove_finished(arguments.hc, mirrors)
    start_missing(arguments, wanted, mirrors)
    remove_unwanted(arguments.hc, wanted, mirrors)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--herdr", required=True)
    parser.add_argument("--rex", required=True)
    parser.add_argument("--hc", required=True)
    parser.add_argument("--python", required=True)
    parser.add_argument("--package-root", required=True)
    parser.add_argument("--status-file", required=True)
    arguments = parser.parse_args()
    client = AgentMultiplexers(arguments.herdr, arguments.rex)
    while True:
        agents = client.list_agents()
        if agents is not None:
            write_agents(arguments.status_file, agents)
            mirrors = list_mirrors(arguments.hc)
            if mirrors is not None:
                reconcile(arguments, agents, mirrors)
        time.sleep(CYCLE_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
