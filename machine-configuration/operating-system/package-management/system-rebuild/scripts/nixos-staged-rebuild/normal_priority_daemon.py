import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

SHARED_DAEMON = "daemon"
START_TIMEOUT_SECONDS = 3
CONNECTION_RETRY_SECONDS = 0.02


def accepts_connections(socket_path):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        try:
            connection.connect(str(socket_path))
        except OSError:
            return False
    return True


def becomes_ready(daemon, socket_path):
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while time.monotonic() < deadline and daemon.poll() is None:
        if accepts_connections(socket_path):
            return True
        time.sleep(CONNECTION_RETRY_SECONDS)
    return False


@contextmanager
def normal_priority_daemon(directory):
    socket_path = Path(directory) / "nix-daemon.socket"
    try:
        daemon = subprocess.Popen(
            ["nix-daemon", "--daemon"],
            env={**os.environ, "NIX_DAEMON_SOCKET_PATH": str(socket_path)},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError as error:
        print(f"using the shared Nix daemon: {error}", file=sys.stderr)
        yield SHARED_DAEMON
        return
    try:
        if becomes_ready(daemon, socket_path):
            yield f"unix://{socket_path}"
        else:
            print("using the shared Nix daemon: ours did not start", file=sys.stderr)
            yield SHARED_DAEMON
    finally:
        daemon.terminate()
        daemon.wait()
