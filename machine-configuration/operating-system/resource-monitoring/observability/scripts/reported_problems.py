import json
import os
from pathlib import Path


def reported_problems() -> list[dict]:
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    path = state / "dotfiles" / "observability" / "health-problems.json"
    try:
        problems = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    return [
        {"problem": name, "reason": problem["reason"], "reported": problem["reported"]}
        for name, problem in problems.items()
        if problem["failing_now"]
    ]
