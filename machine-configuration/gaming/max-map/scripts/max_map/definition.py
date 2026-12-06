from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

DEFINITION_ENVIRONMENT_VARIABLE = "MAX_MAP_DEFINITION"


@dataclass(frozen=True)
class Application:
    name: str
    running: str
    stop: str
    start: str


@dataclass(frozen=True)
class Optimization:
    name: str
    active: str
    enable: str
    disable: str


@dataclass(frozen=True)
class MaxMapDefinition:
    applications: dict[str, Application]
    optimizations: dict[str, Optimization]


def load_definition() -> MaxMapDefinition:
    definition_path = os.environ.get(DEFINITION_ENVIRONMENT_VARIABLE)
    if not definition_path:
        raise SystemExit(
            f"max-map: {DEFINITION_ENVIRONMENT_VARIABLE} is unset; run the packaged max-map command"
        )
    raw_definition = json.loads(Path(definition_path).read_text())
    return MaxMapDefinition(
        applications={
            name: Application(name=name, **entry)
            for name, entry in raw_definition.get("applications", {}).items()
        },
        optimizations={
            name: Optimization(name=name, **entry)
            for name, entry in raw_definition.get("optimizations", {}).items()
        },
    )
