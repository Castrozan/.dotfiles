import json
import subprocess

COMMAND_TIMEOUT_SECONDS = 10


class HerdrClient:
    def __init__(self, herdr_binary):
        self.herdr_binary = herdr_binary

    def run(self, arguments):
        try:
            return subprocess.run(
                [self.herdr_binary, *arguments],
                capture_output=True,
                text=True,
                timeout=COMMAND_TIMEOUT_SECONDS,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None

    def list_agents(self):
        completed = self.run(["agent", "list"])
        if completed is None or completed.returncode != 0:
            return None
        try:
            return json.loads(completed.stdout)["result"]["agents"]
        except (ValueError, KeyError, TypeError):
            return None

    def read_pane(self, pane_id):
        completed = self.run(["pane", "read", pane_id, "--source", "visible", "--ansi"])
        if completed is None or completed.returncode != 0:
            return None
        return completed.stdout

    def send_keys(self, pane_id, keys):
        return self.run(["pane", "send-keys", pane_id, *keys])

    def send_text(self, pane_id, text):
        return self.run(["pane", "send-text", pane_id, text])
