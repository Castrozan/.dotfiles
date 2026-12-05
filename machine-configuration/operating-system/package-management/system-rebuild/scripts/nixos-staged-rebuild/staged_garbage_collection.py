import subprocess

BACKGROUND_GARBAGE_COLLECTION_UNIT = "nix-free-space-garbage-collection.service"


def start_background_garbage_collection():
    subprocess.run(
        ["systemctl", "start", "--no-block", BACKGROUND_GARBAGE_COLLECTION_UNIT],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
