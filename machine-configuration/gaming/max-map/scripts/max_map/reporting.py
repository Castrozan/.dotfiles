from __future__ import annotations

from definition import MaxMapDefinition
from held_state import HeldState
from max_mode import Outcome


def print_outcomes(title: str, outcomes: list[Outcome]) -> None:
    print(title)
    if not outcomes:
        print("  (the map is empty)")
    for outcome in outcomes:
        line = f"  {outcome.verb.upper():<10} {outcome.name}"
        if outcome.detail:
            line += f": {outcome.detail}"
        print(line)


def print_next_steps(steps: list[str]) -> None:
    print()
    print("Next steps for agents:")
    for step in steps:
        print(f"  - {step}")


def joined_or_none(names: list[str]) -> str:
    return ", ".join(names) if names else "none"


def held_summary(held_state: HeldState) -> str:
    return (
        f"applications stopped by max-map: {joined_or_none(held_state.stopped_applications)}; "
        f"optimizations enabled by max-map: {joined_or_none(held_state.enabled_optimizations)}"
    )


def failure_steps(outcomes: list[Outcome], retry_command: str) -> list[str]:
    failed_names = [outcome.name for outcome in outcomes if outcome.failed]
    if not failed_names:
        return []
    return [
        f"These entries failed: {', '.join(failed_names)}. Read each FAILED line, run its command by hand to see the full error, fix the cause, then rerun `{retry_command}`.",
        "A rerun retries every failed entry, so do not edit the max-map state file by hand.",
    ]


def on_steps(
    definition: MaxMapDefinition,
    held_state: HeldState,
    outcomes: list[Outcome],
    keep_names: list[str],
) -> list[str]:
    steps: list[str] = []
    unknown_names = [name for name in keep_names if name not in definition.applications]
    if unknown_names:
        steps.append(
            f"Whitelist names not in the map were ignored: {', '.join(unknown_names)}. "
            f"Mapped applications: {joined_or_none(list(definition.applications))}."
        )
    keep_argument_text = f" -- {' '.join(keep_names)}" if keep_names else ""
    steps += failure_steps(outcomes, f"max-map on{keep_argument_text}")
    if held_state.is_empty():
        steps.append("Nothing is held, so `max-map off` has nothing to restore.")
    else:
        steps.append(f"Held now: {held_summary(held_state)}.")
        steps.append(
            "Start the heavy workload now. When it ends, run `max-map off` to restart and disable exactly what is held."
        )
    steps.append(
        "To let another application run, rerun `max-map on -- <names>` with the full whitelist; "
        "whitelisted entries max-map stopped are restarted."
    )
    return steps


def off_steps(held_state: HeldState, outcomes: list[Outcome]) -> list[str]:
    steps = failure_steps(outcomes, "max-map off")
    if held_state.is_empty():
        steps.append("Everything max-map held is back to normal; nothing is held now.")
    else:
        steps.append(f"Still held: {held_summary(held_state)}.")
    return steps


def status_steps(held_state: HeldState) -> list[str]:
    if held_state.is_empty():
        return [
            "Nothing is held. Before a heavy workload run `max-map on -- <applications to keep running>`."
        ]
    return [
        f"max-map is holding resources: {held_summary(held_state)}.",
        "Run `max-map off` to give them back once the heavy workload has ended.",
    ]
