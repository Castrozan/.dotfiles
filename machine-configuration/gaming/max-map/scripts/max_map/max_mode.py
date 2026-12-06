from __future__ import annotations

from dataclasses import dataclass

from definition import Application, MaxMapDefinition, Optimization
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


def enter_application(
    name: str, application: Application, held_state: HeldState, keep_names: list[str]
) -> Outcome:
    held = held_state.stopped_applications
    if name in keep_names:
        if name not in held:
            return Outcome("kept", name, "whitelisted")
        failure = transition(application.start, application.running, True, "start")
        if failure:
            return Outcome("failed", name, failure, failed=True)
        release_from_held(held, name, held_state)
        return Outcome("restarted", name, "whitelisted now; max-map had stopped it")
    return stop_application(name, application, held_state)


def stop_application(
    name: str, application: Application, held_state: HeldState
) -> Outcome:
    held = held_state.stopped_applications
    if not check_holds(application.running):
        detail = "already stopped by max-map" if name in held else "not running"
        return Outcome("idle", name, detail)
    if failure := transition(application.stop, application.running, False, "stop"):
        return Outcome("failed", name, failure, failed=True)
    record_as_held(held, name, held_state)
    return Outcome("stopped", name)


def enter_optimization(
    name: str, optimization: Optimization, held_state: HeldState
) -> Outcome:
    held = held_state.enabled_optimizations
    if check_holds(optimization.active):
        detail = (
            "enabled by max-map"
            if name in held
            else "already on outside max-map; off will leave it on"
        )
        return Outcome("active", name, detail)
    if failure := transition(optimization.enable, optimization.active, True, "enable"):
        return Outcome("failed", name, failure, failed=True)
    record_as_held(held, name, held_state)
    return Outcome("enabled", name)


def enter_max_mode(
    definition: MaxMapDefinition, held_state: HeldState, keep_names: list[str]
) -> list[Outcome]:
    outcomes = [
        enter_application(name, application, held_state, keep_names)
        for name, application in definition.applications.items()
    ]
    outcomes.extend(
        enter_optimization(name, optimization, held_state)
        for name, optimization in definition.optimizations.items()
    )
    return outcomes


def leave_application(
    name: str, definition: MaxMapDefinition, held_state: HeldState
) -> Outcome:
    held = held_state.stopped_applications
    application = definition.applications.get(name)
    if application is None:
        release_from_held(held, name, held_state)
        return Outcome(
            "dropped", name, "no longer in the map; start it by hand if needed"
        )
    if check_holds(application.running):
        release_from_held(held, name, held_state)
        return Outcome("running", name, "already running again")
    if failure := transition(application.start, application.running, True, "start"):
        return Outcome("failed", name, failure, failed=True)
    release_from_held(held, name, held_state)
    return Outcome("restarted", name)


def leave_optimization(
    name: str, definition: MaxMapDefinition, held_state: HeldState
) -> Outcome:
    held = held_state.enabled_optimizations
    optimization = definition.optimizations.get(name)
    if optimization is None:
        release_from_held(held, name, held_state)
        return Outcome(
            "dropped", name, "no longer in the map; disable it by hand if needed"
        )
    if not check_holds(optimization.active):
        release_from_held(held, name, held_state)
        return Outcome("inactive", name, "already off")
    if failure := transition(
        optimization.disable, optimization.active, False, "disable"
    ):
        return Outcome("failed", name, failure, failed=True)
    release_from_held(held, name, held_state)
    return Outcome("disabled", name)


def leave_max_mode(
    definition: MaxMapDefinition, held_state: HeldState
) -> list[Outcome]:
    outcomes = [
        leave_application(name, definition, held_state)
        for name in list(held_state.stopped_applications)
    ]
    outcomes.extend(
        leave_optimization(name, definition, held_state)
        for name in list(held_state.enabled_optimizations)
    )
    return outcomes


def survey_applications(
    definition: MaxMapDefinition, held_state: HeldState
) -> list[Outcome]:
    outcomes: list[Outcome] = []
    for name, application in definition.applications.items():
        verb = "running" if check_holds(application.running) else "stopped"
        detail = "held by max-map" if name in held_state.stopped_applications else ""
        outcomes.append(Outcome(verb, name, detail))
    return outcomes


def survey(definition: MaxMapDefinition, held_state: HeldState) -> list[Outcome]:
    outcomes = survey_applications(definition, held_state)
    for name, optimization in definition.optimizations.items():
        verb = "active" if check_holds(optimization.active) else "inactive"
        detail = "held by max-map" if name in held_state.enabled_optimizations else ""
        outcomes.append(Outcome(verb, name, detail))
    return outcomes
