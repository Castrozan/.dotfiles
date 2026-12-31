import os
import sys
import time

FIRST_CHECK_SECONDS = 60
CHECK_SECONDS = 2
UNUSED_SECONDS = 300
EXIT_SECONDS = 10
HIGHEST_INHERITED_DESCRIPTOR = 1024


def process_started_before(process_identifier, moment):
    import psutil

    try:
        process = psutil.Process(process_identifier)
        return process if process.create_time() <= moment else None
    except psutil.NoSuchProcess:
        return None


def adopts_orphans(process):
    return process.pid == 1 or process.name() == "systemd"


def is_open(process):
    import psutil

    if process is None:
        return False
    try:
        return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


def has_client(browser):
    import psutil

    try:
        connections = browser.net_connections(kind="tcp")
    except psutil.NoSuchProcess:
        return False
    return any(
        connection.status == psutil.CONN_ESTABLISHED for connection in connections
    )


def close(browser):
    import psutil

    try:
        browser.terminate()
        browser.wait(EXIT_SECONDS)
    except psutil.TimeoutExpired:
        browser.kill()
    except psutil.NoSuchProcess:
        return


def close_once_unused(browser_identifier, starter_identifier, accepts_clients):
    launched_at = time.time()
    time.sleep(FIRST_CHECK_SECONDS)
    browser = process_started_before(browser_identifier, launched_at)
    starter = process_started_before(starter_identifier, launched_at)
    used_at = time.monotonic()
    while is_open(browser):
        if accepts_clients:
            in_use = has_client(browser)
        else:
            in_use = is_open(starter) and not adopts_orphans(starter)
        if in_use:
            used_at = time.monotonic()
        elif time.monotonic() - used_at >= UNUSED_SECONDS:
            close(browser)
            return
        time.sleep(CHECK_SECONDS)


def main():
    os.setsid()
    os.closerange(3, HIGHEST_INHERITED_DESCRIPTOR)
    browser_identifier, starter_identifier, *browser_arguments = sys.argv[1:]
    accepts_clients = any(
        argument.startswith("--remote-debugging-port")
        for argument in browser_arguments
    )
    close_once_unused(
        int(browser_identifier), int(starter_identifier), accepts_clients
    )


if __name__ == "__main__":
    main()
