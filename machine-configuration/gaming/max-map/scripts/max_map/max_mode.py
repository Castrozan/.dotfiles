from __future__ import annotations

from dataclasses import dataclass

from definition import MaxMapDefinition
from held_state import HeldState, save_held_state
from shell_commands import check_holds, transition


@dataclass(frozen=True)
class Outcome:
    verb: str
    name: str
    detail: str = ""
    failed: bool = False


def release_from_held(held_names: list[str], name: str, held_state: HeldState) -> None:
    held_names.remove(name)
    save_held_state(held_state)


def record_as_held(held_names: list[str], name: str, held_state: HeldState) -> None:
    if name not in held_names:
        held_names.append(name)
    save_held_state(held_state)


def enter_max_mode(
    definition: MaxMapDefinition, held_state: HeldState, keep_names: list[str]
) -> list[Outcome]:
    outcomes: list[Outcome] = []
    held_applications = held_state.stopped_applications
    for name, application in definition.applications.items():
        if name in keep_names and name not in held_applications:
            outcomes.append(Outcome("kept", name, "whitelisted"))
        elif name in keep_names:
            failure = transition(application.start, application.running, True, "start")
            if failure:
                outcomes.append(Outcome("failed", name, failure, failed=True))
                continue
            release_from_held(held_applications, name, held_state)
            outcomes.append(
                Outcome("restarted", name, "whitelisted now; max-map had stopped it")
            )
        elif not check_holds(application.running):
            detail = (
                "already stopped by max-map"
                if name in held_applications
                else "not running"
            )
            outcomes.append(Outcome("idle", name, detail))
        elif failure := transition(
            application.stop, application.running, False, "stop"
        ):
            outcomes.append(Outcome("failed", name, failure, failed=True))
        else:
            record_as_held(held_applications, name, held_state)
            outcomes.append(Outcome("stopped", name))
    held_optimizations = held_state.enabled_optimizations
    for name, optimization in definition.optimizations.items():
        if check_holds(optimization.active):
            detail = (
                "enabled by max-map"
                if name in held_optimizations
                else "already on outside max-map; off will leave it on"
            )
            outcomes.append(Outcome("active", name, detail))
        elif failure := transition(
            optimization.enable, optimization.active, True, "enable"
        ):
            outcomes.append(Outcome("failed", name, failure, failed=True))
        else:
            record_as_held(held_optimizations, name, held_state)
            outcomes.append(Outcome("enabled", name))
    return outcomes


def leave_max_mode(
    definition: MaxMapDefinition, held_state: HeldState
) -> list[Outcome]:
    outcomes: list[Outcome] = []
    held_applications = held_state.stopped_applications
    for name in list(held_applications):
        application = definition.applications.get(name)
        if application is None:
            release_from_held(held_applications, name, held_state)
            outcomes.append(
                Outcome(
                    "dropped", name, "no longer in the map; start it by hand if needed"
                )
            )
        elif check_holds(application.running):
            release_from_held(held_applications, name, held_state)
            outcomes.append(Outcome("running", name, "already running again"))
        elif failure := transition(
            application.start, application.running, True, "start"
        ):
            outcomes.append(Outcome("failed", name, failure, failed=True))
        else:
            release_from_held(held_applications, name, held_state)
            outcomes.append(Outcome("restarted", name))
    held_optimizations = held_state.enabled_optimizations
    for name in list(held_optimizations):
        optimization = definition.optimizations.get(name)
        if optimization is None:
            release_from_held(held_optimizations, name, held_state)
            outcomes.append(
                Outcome(
                    "dropped",
                    name,
                    "no longer in the map; disable it by hand if needed",
                )
            )
        elif not check_holds(optimization.active):
            release_from_held(held_optimizations, name, held_state)
            outcomes.append(Outcome("inactive", name, "already off"))
        elif failure := transition(
            optimization.disable, optimization.active, False, "disable"
        ):
            outcomes.append(Outcome("failed", name, failure, failed=True))
        else:
            release_from_held(held_optimizations, name, held_state)
            outcomes.append(Outcome("disabled", name))
    return outcomes


def survey(definition: MaxMapDefinition, held_state: HeldState) -> list[Outcome]:
    outcomes: list[Outcome] = []
    for name, application in definition.applications.items():
        verb = "running" if check_holds(application.running) else "stopped"
        detail = "held by max-map" if name in held_state.stopped_applications else ""
        outcomes.append(Outcome(verb, name, detail))
    for name, optimization in definition.optimizations.items():
        verb = "active" if check_holds(optimization.active) else "inactive"
        detail = "held by max-map" if name in held_state.enabled_optimizations else ""
        outcomes.append(Outcome(verb, name, detail))
    return outcomes
