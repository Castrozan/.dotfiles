import json
import os
import socket
import sys

from protocol import (
    EXIT_STATUS,
    LENGTH,
    SOCKET_PATH,
    STANDARD_STREAMS,
    receive_exactly,
)


def run_through_launchd(connection, command):
    request = json.dumps(
        {"command": command, "environment": dict(os.environ), "directory": os.getcwd()}
    ).encode()
    socket.send_fds(connection, [LENGTH.pack(len(request))], STANDARD_STREAMS)
    connection.sendall(request)
    return EXIT_STATUS.unpack(receive_exactly(connection, EXIT_STATUS.size))[0]


def main():
    command = sys.argv[1:]
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        try:
            connection.connect(SOCKET_PATH)
        except OSError:
            os.execvp(command[0], command)
        return run_through_launchd(connection, command)


if __name__ == "__main__":
    sys.exit(main())
