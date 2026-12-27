import struct

SOCKET_PATH = "/var/run/dotfiles-interactive-priority.sock"
STANDARD_STREAMS = (0, 1, 2)
LENGTH = struct.Struct("!Q")
EXIT_STATUS = struct.Struct("!i")


def receive_exactly(connection, size):
    content = b""
    while len(content) < size:
        chunk = connection.recv(size - len(content))
        if not chunk:
            raise ConnectionError("the peer closed the connection")
        content += chunk
    return content
