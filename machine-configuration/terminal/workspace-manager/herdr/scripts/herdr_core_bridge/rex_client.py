import json
import subprocess

COMMAND_TIMEOUT_SECONDS = 10
BLOCK_PREFIX = "block:"
AGENT_LISTING_SCRIPT = """
local terminal = "com.superlogical.terminal"
local agents = {}
for _, session in ipairs((rex.call("session.list") or {}).sessions or {}) do
  rex.call("session.attach", { session_id = session.session_id })
  local listing = rex.call("session.list_blocks", { session_id = session.session_id })
  for _, block in ipairs(listing and listing.blocks or {}) do
    if block.creator_name == terminal then
      local target = { session_id = session.session_id, block_id = block.block_id }
      local status = rex.block.call(terminal, "program_status", target)
      for _, record in ipairs(status and status.records or {}) do
        if not record.id and record.effective_app then
          local title = rex.block.call(terminal, "title", target)
          local process = rex.block.call(terminal, "process", target)
          local running = process and (process.foreground or process.child)
          agents[#agents + 1] = {
            pane_id = block.block_id,
            terminal_id = block.block_id,
            agent = record.effective_app,
            agent_status = record.state,
            terminal_title = title and title.title,
            cwd = running and running.cwd,
          }
        end
      end
    end
  end
end
return { agents = agents }
"""
AGENT_APPLICATIONS = {
    "claude-code": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "pi": "pi",
}
REX_KEY_NAMES = {"esc": "escape"}


class RexClient:
    def __init__(self, rex_binary):
        self.rex_binary = rex_binary

    def run(self, arguments):
        try:
            return subprocess.run(
                [self.rex_binary, "--autostart=false", *arguments],
                capture_output=True,
                text=True,
                timeout=COMMAND_TIMEOUT_SECONDS,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None

    def list_agents(self):
        completed = self.run(["do", "-e", AGENT_LISTING_SCRIPT, "--json"])
        if completed is None or completed.returncode != 0:
            return None
        try:
            agents = json.loads(completed.stdout)["agents"] or []
            return [
                {**agent, "agent": AGENT_APPLICATIONS[agent["agent"]]}
                for agent in agents
                if agent["agent"] in AGENT_APPLICATIONS
            ]
        except (ValueError, KeyError, TypeError):
            return None

    def read_pane(self, pane_id):
        completed = self.run(["capture", "-b", pane_id, "--format", "vt"])
        if completed is None or completed.returncode != 0:
            return None
        return completed.stdout

    def send_keys(self, pane_id, keys):
        named_keys = [REX_KEY_NAMES.get(key, key) for key in keys]
        return self.run(["send-key", "-b", pane_id, *named_keys])

    def send_text(self, pane_id, text):
        return self.run(["send", "-b", pane_id, "--", text])
