import argparse
import csv
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VOICE_DIRECTORY = Path(__file__).resolve().parent.parent
BLOOD_APP = "/Applications/Blood Hex.app"
BLOOD_HEX = f"{BLOOD_APP}/Contents/MacOS/blood-hex"
BLOOD_HOME = Path.home() / ".blood-hex"
BLOOD_DATABASE = BLOOD_HOME / "history.sqlite"
BLOOD_SOCKET = BLOOD_HOME / "ctl.sock"
BLOOD_LOG = BLOOD_HOME / "blood-hex.log"
BLOOD_SPEECH_MODEL = (
    Path.home()
    / "Library/Application Support/hex/models/cohere-transcribe-2.0-Q8_0.gguf"
)


def wait_until(condition, seconds, failure):
    deadline = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > deadline:
            raise RuntimeError(failure)
        time.sleep(0.1)


def is_running(executable):
    return (
        subprocess.run(
            ["/usr/bin/pgrep", "-f", f"^(/nix/store/[^/]+)?{executable}"],
            capture_output=True,
        ).returncode
        == 0
    )


def blood_state():
    try:
        return ask_blood("state")
    except OSError:
        return ""


def ask_blood(command):
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(5)
        connection.connect(str(BLOOD_SOCKET))
        connection.sendall(f"{command}\n".encode())
        return connection.makefile().read().strip()


def keep_speech_model_when_macos_reopens_blood():
    subprocess.run(
        ["/bin/launchctl", "setenv", "BLOOD_HEX_MODEL", str(BLOOD_SPEECH_MODEL)],
        check=True,
    )


def blood_uses_chosen_speech_model():
    wait_until(
        lambda: "asr=ready" in blood_state(), 30, "Blood Hex did not become ready"
    )
    return any(
        line.startswith("*") and f"({BLOOD_SPEECH_MODEL.name})" in line
        for line in ask_blood("models").splitlines()
    )


def configure_blood():
    environment = {**os.environ, "BLOOD_HEX_HOME": str(BLOOD_HOME)}

    def blood(*arguments):
        subprocess.run(
            [BLOOD_HEX, *arguments],
            env=environment,
            check=True,
            stdout=subprocess.DEVNULL,
        )

    BLOOD_HOME.mkdir(mode=0o700, exist_ok=True)
    blood("--import-hex")
    vocabulary = json.loads((VOICE_DIRECTORY / "hex-vocabulary.json").read_text())
    with tempfile.NamedTemporaryFile("w", suffix=".csv", newline="") as table:
        rows = csv.writer(table)
        rows.writerow(["term", "sounds_like"])
        rows.writerows((term, "|".join(heard)) for term, heard in vocabulary.items())
        table.flush()
        blood("vocab", "import-csv", table.name)
    settings = json.loads((VOICE_DIRECTORY / "blood-hex-settings.json").read_text())
    for key, value in settings.items():
        blood("--setting", key, value)
    blood("router", "set", "send", "off")


def quit_blood():
    if is_running(BLOOD_HEX):
        ask_blood("quit")
        wait_until(lambda: not is_running(BLOOD_HEX), 10, "Blood Hex did not quit")


def start_blood():
    if not BLOOD_SPEECH_MODEL.exists():
        raise RuntimeError(f"the speech model is missing: {BLOOD_SPEECH_MODEL}")
    keep_speech_model_when_macos_reopens_blood()
    quit_blood()
    configure_blood()
    subprocess.run(
        [
            "/usr/bin/open",
            "-n",
            "-g",
            "--env",
            f"BLOOD_HEX_HOME={BLOOD_HOME}",
            "--env",
            f"BLOOD_HEX_MODEL={BLOOD_SPEECH_MODEL}",
            "--stdout",
            str(BLOOD_LOG),
            "--stderr",
            str(BLOOD_LOG),
            BLOOD_APP,
            "--args",
            "--db",
            str(BLOOD_DATABASE),
            "--socket",
            str(BLOOD_SOCKET),
        ],
        check=True,
    )
    wait_until(
        lambda: "asr=ready" in blood_state(), 30, "Blood Hex did not become ready"
    )


def show_history(query):
    subprocess.run(
        [
            BLOOD_HEX,
            "--history",
            *([query] if query else []),
            "--db",
            str(BLOOD_DATABASE),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(
        prog="hex-edition",
        description="Start Blood Hex or read the dictations it kept.",
    )
    commands = parser.add_subparsers(dest="requested", required=True)
    commands.add_parser("start", help="open Blood Hex")
    history = commands.add_parser("history", help="read the dictations Blood Hex kept")
    history.add_argument("query", nargs="?", help="words to search for")
    arguments = parser.parse_args()
    if arguments.requested == "history":
        show_history(arguments.query)
        return
    if is_running(BLOOD_HEX):
        keep_speech_model_when_macos_reopens_blood()
        if blood_uses_chosen_speech_model():
            return
    start_blood()


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as failure:
        print(f"hex-edition: {failure}", file=sys.stderr)
        sys.exit(1)
