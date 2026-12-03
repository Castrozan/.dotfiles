import json
import os
import tempfile
import time

STALE_SECONDS = 30


def write_agents(path, agents):
    entries = {
        agent["pane_id"]: {
            "status": agent.get("agent_status"),
            "agent": agent.get("agent"),
            "title": agent.get("terminal_title_stripped")
            or agent.get("terminal_title")
            or "",
        }
        for agent in agents
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(descriptor, "w") as handle:
        json.dump({"updated": time.time(), "agents": entries}, handle)
    os.replace(temporary, path)


def read_agents(path, now=None):
    try:
        with open(path) as handle:
            record = json.load(handle)
        fresh = (now or time.time()) - record["updated"] < STALE_SECONDS
        return record["agents"] if fresh else None
    except (OSError, ValueError, KeyError, TypeError):
        return None
