from __future__ import annotations

import argparse
import sys

from definition import MaxMapDefinition, load_definition
from held_state import load_held_state, state_file_path
from max_mode import enter_max_mode, leave_max_mode, survey
from reporting import (
    off_steps,
    on_steps,
    print_next_steps,
    print_outcomes,
    status_steps,
)

EXIT_SUCCESS = 0
EXIT_PARTIAL_FAILURE = 1
EXIT_USAGE_ERROR = 2


def normalize_keep_names(raw_names: list[str]) -> list[str]:
    names: list[str] = []
    for raw_name in raw_names:
        for piece in raw_name.split(","):
            stripped = piece.strip()
            if stripped and stripped not in names:
                names.append(stripped)
    return names


def help_epilog(definition: MaxMapDefinition) -> str:
    application_lines = (
        "\n".join(f"  {name}" for name in definition.applications) or "  (none)"
    )
    optimization_lines = (
        "\n".join(f"  {name}" for name in definition.optimizations) or "  (none)"
    )
    return f"""\
Mapped applications (stopped by `on` unless whitelisted):
{application_lines}

Mapped optimizations (enabled by `on`, disabled by `off`):
{optimization_lines}

Whitelist:
  Names after `on --` keep running. Commas are accepted: `max-map -- discord, chrome`.
  A bare `max-map -- <names>` means `max-map on -- <names>`. The whitelist applies to
  that run only; a later `on` with a different whitelist restarts whitelisted entries
  that max-map had stopped.

State:
  max-map records only what it changed, in {state_file_path()}.
  `off` restores exactly that record. Applications it found already stopped and
  optimizations it found already active are never touched by `off`.

Exit codes:
  0 every step succeeded; 1 at least one entry failed (see FAILED lines); 2 usage error.

Agent procedure:
  1. Run `max-map status` to see what runs and what is held.
  2. Run `max-map on -- <applications the user wants kept>` before the workload.
  3. Run `max-map off` after it. Every command ends with "Next steps for agents".

The map is declared in Nix (option `maxMap` in the dotfiles repo) and applied by rebuild.
`mm` is an alias of `max-map`.
"""


def build_parser(definition: MaxMapDefinition) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="max-map",
        description=(
            "Free the machine for a heavy workload: stop mapped applications, "
            "enable mapped optimizations, and restore both afterwards."
        ),
        epilog=help_epilog(definition),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subcommands = parser.add_subparsers(dest="subcommand", metavar="{on,off,status}")
    on_parser = subcommands.add_parser(
        "on",
        help="stop running mapped applications except the whitelist and enable every mapped optimization",
    )
    on_parser.add_argument(
        "keep",
        nargs="*",
        metavar="APPLICATION",
        help="applications to keep running, usually written after `--`",
    )
    subcommands.add_parser(
        "off",
        help="restart the applications and disable the optimizations max-map holds",
    )
    subcommands.add_parser(
        "status", help="show every mapped entry and what max-map holds"
    )
    return parser


def exit_code_for(outcomes: list) -> int:
    return (
        EXIT_PARTIAL_FAILURE
        if any(outcome.failed for outcome in outcomes)
        else EXIT_SUCCESS
    )


def run_on(parsed, definition: MaxMapDefinition, held_state) -> int:
    keep_names = normalize_keep_names(parsed.keep)
    outcomes = enter_max_mode(definition, held_state, keep_names)
    print_outcomes("max-map on", outcomes)
    print_next_steps(on_steps(definition, held_state, outcomes, keep_names))
    return exit_code_for(outcomes)


def normalize_arguments(arguments: list[str]) -> list[str]:
    if arguments and arguments[0] == "--":
        return ["on", *arguments]
    return arguments


def main(arguments: list[str]) -> int:
    definition = load_definition()
    parser = build_parser(definition)
    arguments = normalize_arguments(arguments)
    if not arguments:
        parser.print_help()
        return EXIT_USAGE_ERROR
    parsed = parser.parse_args(arguments)
    held_state = load_held_state()
    return run_command(parsed, definition, held_state)


def run_command(parsed, definition, held_state) -> int:
    if parsed.subcommand == "on":
        return run_on(parsed, definition, held_state)
    if parsed.subcommand == "off":
        outcomes = leave_max_mode(definition, held_state)
        print_outcomes("max-map off", outcomes)
        print_next_steps(off_steps(held_state, outcomes))
        return exit_code_for(outcomes)
    print_outcomes("max-map status", survey(definition, held_state))
    print_next_steps(status_steps(held_state))
    return EXIT_SUCCESS


sys.exit(main(sys.argv[1:]))
