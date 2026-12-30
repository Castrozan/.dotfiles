import argparse
import os
import select
import sys
import termios
import time
import tty

from .frame import screen_frame, status_report, title_report
from .agent_multiplexers import AgentMultiplexers
from .input_keys import InputDecoder
from .status_file import read_agents

FAST_INTERVAL_SECONDS = 0.6
SLOW_INTERVAL_SECONDS = 5.0
ACTIVE_SECONDS = 30
FAILURES_BEFORE_EXIT = 5


def terminal_rows():
    try:
        return os.get_terminal_size(sys.stdout.fileno()).lines
    except OSError:
        return 0


def forward_actions(client, pane_id, actions):
    keys = []
    for action in actions:
        if action.kind == "key":
            keys.append(action.value)
            continue
        if keys:
            client.send_keys(pane_id, keys)
            keys = []
        client.send_text(pane_id, action.value)
    if keys:
        client.send_keys(pane_id, keys)


class Mirror:
    def __init__(self, client, pane_id, status_path):
        self.client = client
        self.pane_id = pane_id
        self.status_path = status_path
        self.decoder = InputDecoder()
        self.last_frame = None
        self.last_report = None
        self.last_input = 0.0
        self.failures = 0
        self.next_read = 0.0
        self.next_status = 0.0
        self.status = None

    def refresh_status(self, now):
        if now < self.next_status:
            return True
        self.next_status = now + 2
        agents = read_agents(self.status_path)
        if agents is None:
            return True
        entry = agents.get(self.pane_id)
        if entry is None:
            return False
        report = (entry["status"], entry["agent"], entry["title"])
        if report != self.last_report:
            self.last_report = report
            self.status = entry["status"]
            sys.stdout.write(
                title_report(entry["title"])
                + status_report(entry["status"], entry["agent"])
            )
            sys.stdout.flush()
        return True

    def redraw(self):
        text = self.client.read_pane(self.pane_id)
        if text is None:
            self.failures += 1
            return self.failures < FAILURES_BEFORE_EXIT
        self.failures = 0
        frame = screen_frame(text, terminal_rows())
        if frame != self.last_frame:
            self.last_frame = frame
            sys.stdout.write(frame)
            sys.stdout.flush()
        return True

    def interval(self, now):
        if self.status == "working" or now - self.last_input < ACTIVE_SECONDS:
            return FAST_INTERVAL_SECONDS
        return SLOW_INTERVAL_SECONDS

    def handle_input(self, now):
        data = os.read(sys.stdin.fileno(), 4096)
        if not data:
            return False
        forward_actions(self.client, self.pane_id, self.decoder.feed(data))
        self.last_input = now
        self.next_read = 0.0
        return True

    def tick(self):
        now = time.monotonic()
        if not self.refresh_status(now):
            return False
        if now >= self.next_read:
            if not self.redraw():
                return False
            self.next_read = time.monotonic() + self.interval(now)
        ready, _, _ = select.select([sys.stdin], [], [], 0.2)
        return not ready or self.handle_input(time.monotonic())

    def run(self):
        sys.stdout.write("\x1b[2J")
        while True:
            if not self.tick():
                return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--herdr", required=True)
    parser.add_argument("--rex", required=True)
    parser.add_argument("--status-file", required=True)
    parser.add_argument("pane_id")
    arguments = parser.parse_args()
    mirror = Mirror(
        AgentMultiplexers(arguments.herdr, arguments.rex),
        arguments.pane_id,
        arguments.status_file,
    )
    saved = termios.tcgetattr(sys.stdin.fileno()) if sys.stdin.isatty() else None
    try:
        if saved is not None:
            tty.setraw(sys.stdin.fileno())
        return mirror.run()
    finally:
        if saved is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, saved)


if __name__ == "__main__":
    sys.exit(main())
