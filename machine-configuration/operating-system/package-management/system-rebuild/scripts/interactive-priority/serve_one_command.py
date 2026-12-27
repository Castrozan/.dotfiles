import json
import os
import signal
import socket
import subprocess
import threading

from protocol import EXIT_STATUS, LENGTH, STANDARD_STREAMS, receive_exactly


def start_command(connection):
    header, streams, _, _ = socket.recv_fds(
        connection, LENGTH.size, len(STANDARD_STREAMS)
    )
    header += receive_exactly(connection, LENGTH.size - len(header))
    request = json.loads(receive_exactly(connection, LENGTH.unpack(header)[0]))
    standard_input, standard_output, standard_error = streams
    child = subprocess.Popen(
        request["command"],
        env=request["environment"],
        cwd=request["directory"],
        stdin=standard_input,
        stdout=standard_output,
        stderr=standard_error,
        start_new_session=True,
    )
    for stream in streams:
        os.close(stream)
    return child


def stop_when_caller_leaves(connection, child):
    if not connection.recv(1) and child.poll() is None:
        os.killpg(child.pid, signal.SIGTERM)


def shell_exit_status(return_code):
    return return_code if return_code >= 0 else 128 - return_code


def main():
    with socket.socket(fileno=0) as connection:
        child = start_command(connection)
        threading.Thread(
            target=stop_when_caller_leaves, args=(connection, child), daemon=True
        ).start()
        exit_status = shell_exit_status(child.wait())
        try:
            connection.sendall(EXIT_STATUS.pack(exit_status))
        except OSError:
            pass
        os._exit(0)


if __name__ == "__main__":
    main()
