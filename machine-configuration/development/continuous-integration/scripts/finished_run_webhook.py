import hashlib
import hmac
import json
import os
import signal
import socket
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import mac_ci_fallback
from github_actions import GitHubActions

LARGEST_GITHUB_DELIVERY_BYTES = 25_000_000


def is_signed_by_github(secret, body, signature):
    expected = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.encode())


def unsuccessful_main_run(event, delivery):
    if event != "workflow_run" or delivery["action"] != "completed":
        return None
    run = delivery["workflow_run"]
    if run["event"] != "push" or run["head_branch"] != "main":
        return None
    return None if run["conclusion"] == "success" else run["id"]


class FinishedRunRequest(BaseHTTPRequestHandler):
    timeout = 10
    run_id = None

    def __init__(self, connection, secret):
        self.secret = secret
        super().__init__(connection, ("tunnel", 0), None)

    def answer(self, status):
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        if not 0 < length <= LARGEST_GITHUB_DELIVERY_BYTES:
            self.answer(400)
            return
        body = self.rfile.read(length)
        signature = self.headers.get("X-Hub-Signature-256", "")
        if not is_signed_by_github(self.secret, body, signature):
            self.answer(403)
            return
        self.run_id = unsuccessful_main_run(
            self.headers.get("X-GitHub-Event"), json.loads(body)
        )
        self.answer(202)


def take_connection_from_launchd():
    connection = socket.socket(fileno=os.dup(sys.stdin.fileno()))
    with open(os.devnull) as nothing:
        os.dup2(nothing.fileno(), sys.stdin.fileno())
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    return connection


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    secret = Path(os.environ["FALLBACK_WEBHOOK_SECRET_FILE"]).read_bytes().strip()
    with take_connection_from_launchd() as connection:
        run_id = FinishedRunRequest(connection, secret).run_id
        connection.shutdown(socket.SHUT_RDWR)
    if run_id is not None:
        mac_ci_fallback.advance(
            GitHubActions(mac_ci_fallback.REPOSITORY),
            run_id,
            mac_ci_fallback.default_state_directory(),
        )


if __name__ == "__main__":
    main()
