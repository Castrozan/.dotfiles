import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RUNNING_SYSTEM = "/run/current-system"
PARALLEL_READERS = 4


def query_store(*arguments):
    return subprocess.run(
        ["nix-store", "--query", *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=True,
    ).stdout.splitlines()


def read_derivation(path):
    try:
        Path(path).read_bytes()
    except OSError:
        return


def read_running_system_derivations():
    try:
        [system_derivation] = query_store("--deriver", RUNNING_SYSTEM)
        closure = query_store("--requisites", system_derivation)
    except (OSError, ValueError, subprocess.SubprocessError):
        return
    with ThreadPoolExecutor(PARALLEL_READERS) as readers:
        list(readers.map(read_derivation, filter(is_derivation, closure)))


def is_derivation(path):
    return path.endswith(".drv")


def start_loading_derivations_nix_will_read():
    threading.Thread(target=read_running_system_derivations, daemon=True).start()
