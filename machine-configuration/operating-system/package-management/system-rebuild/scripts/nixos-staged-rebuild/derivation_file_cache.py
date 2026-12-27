import re
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

RUNNING_SYSTEM = "/run/current-system"
PARALLEL_READERS = 16
SECONDS_BETWEEN_READS = 2
DERIVATION = re.compile(rb'"(/nix/store/[^"]+\.drv)"')


def running_system_derivation():
    return subprocess.run(
        ["nix-store", "--query", "--deriver", RUNNING_SYSTEM],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
    ).stdout.strip()


def referenced_derivations(derivation):
    try:
        return DERIVATION.findall(Path(derivation.decode()).read_bytes())
    except OSError:
        return []


def read_with_everything_it_references(derivation, stopped):
    known = {derivation}
    unread = [derivation]
    with ThreadPoolExecutor(PARALLEL_READERS) as readers:
        while unread and not stopped.is_set():
            referenced = set()
            for references in readers.map(referenced_derivations, unread):
                referenced.update(references)
            unread = list(referenced - known)
            known |= referenced
    return known


def keep_reading(stopped):
    try:
        derivation = running_system_derivation()
    except (OSError, subprocess.SubprocessError):
        return
    derivations = read_with_everything_it_references(derivation, stopped)
    while not stopped.wait(SECONDS_BETWEEN_READS):
        for path in derivations:
            if stopped.is_set():
                return
            referenced_derivations(path)


@contextmanager
def derivation_files_kept_in_memory():
    stopped = threading.Event()
    reader = threading.Thread(target=keep_reading, args=(stopped,), daemon=True)
    reader.start()
    try:
        yield
    finally:
        stopped.set()
