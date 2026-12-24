import hashlib
import hmac
import json
import socket

import pytest
from finished_run_webhook import FinishedRunRequest

SECRET = b"shared with GitHub"


def deliver(secret=SECRET, action="completed", branch="main", conclusion="cancelled"):
    run = {"id": 7, "event": "push", "head_branch": branch, "conclusion": conclusion}
    body = json.dumps({"action": action, "workflow_run": run}).encode()
    signature = hmac.new(secret, body, hashlib.sha256).hexdigest()
    headers = (
        "POST /mac-ci-fallback HTTP/1.1\r\nX-GitHub-Event: workflow_run\r\n"
        f"X-Hub-Signature-256: sha256={signature}\r\nContent-Length: {len(body)}\r\n\r\n"
    )
    github, here = socket.socketpair()
    with github, here:
        github.sendall(headers.encode() + body)
        run_id = FinishedRunRequest(here, SECRET).run_id
        return int(github.recv(4096).split()[1]), run_id


def test_a_delivery_not_signed_with_the_secret_is_refused():
    assert deliver(secret=b"guessed") == (403, None)


def test_an_unsuccessful_main_run_is_handed_on():
    assert deliver() == (202, 7)


@pytest.mark.parametrize(
    "delivery",
    [{"action": "requested"}, {"branch": "feature"}, {"conclusion": "success"}],
)
def test_other_signed_deliveries_are_accepted_and_ignored(delivery):
    assert deliver(**delivery) == (202, None)
