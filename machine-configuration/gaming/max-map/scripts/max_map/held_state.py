from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class HeldState:
    stopped_applications: list[str] = field(default_factory=list)
    enabled_optimizations: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not self.stopped_applications and not self.enabled_optimizations


def state_file_path() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or str(
        Path.home() / ".local" / "state"
    )
    return Path(state_home) / "max-map" / "state.json"


def load_held_state() -> HeldState:
    path = state_file_path()
    if not path.exists():
        return HeldState()
    raw_state = json.loads(path.read_text())
    return HeldState(
        stopped_applications=list(raw_state.get("stoppedApplications", [])),
        enabled_optimizations=list(raw_state.get("enabledOptimizations", [])),
    )


def save_held_state(held_state: HeldState) -> None:
    path = state_file_path()
    if held_state.is_empty():
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps(
            {
                "stoppedApplications": held_state.stopped_applications,
                "enabledOptimizations": held_state.enabled_optimizations,
            },
            indent=2,
        )
    )
    temporary_path.replace(path)
