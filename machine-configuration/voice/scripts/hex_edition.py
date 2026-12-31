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
CLASSIC_APP = "/Applications/Hex.app"
CLASSIC_HEX = f"{CLASSIC_APP}/Contents/MacOS/hex"
BLOOD_APP = "/Applications/Blood Hex.app"
BLOOD_HEX = f"{BLOOD_APP}/Contents/MacOS/blood-hex"
BLOOD_HOME = Path.home() / ".blood-hex"
BLOOD_DATABASE = BLOOD_HOME / "history.sqlite"
BLOOD_SOCKET = BLOOD_HOME / "ctl.sock"
BLOOD_LOG = BLOOD_HOME / "blood-hex.log"
BLOOD_SPEECH_MODEL = (
    Path.home()
    / "Library/Application Support/hex/models/parakeet-unified-en-0.6b-Q8_0.gguf"
)
CHOSEN_EDITION = Path.home() / ".local/state/hex-edition"
EXECUTABLES = {"blood": BLOOD_HEX, "classic": CLASSIC_HEX}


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


def quit_classic():
    if is_running(CLASSIC_HEX):
        subprocess.run([CLASSIC_HEX, "launch-at-login", "off"], check=True)
        subprocess.run([CLASSIC_HEX, "quit"], check=True)
        wait_until(lambda: not is_running(CLASSIC_HEX), 10, "Hex 3.9.1 did not quit")


def start_blood():
    if not BLOOD_SPEECH_MODEL.exists():
        raise RuntimeError(f"the speech model is missing: {BLOOD_SPEECH_MODEL}")
    keep_speech_model_when_macos_reopens_blood()
    quit_blood()
    configure_blood()
    quit_classic()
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


def start_classic():
    quit_blood()
    subprocess.run([CLASSIC_HEX, "start"], check=True)
    subprocess.run([CLASSIC_HEX, "launch-at-login", "on"], check=True)


def chosen_edition():
    if CHOSEN_EDITION.exists():
        return CHOSEN_EDITION.read_text().strip()
    return "blood"


def choose(edition):
    CHOSEN_EDITION.parent.mkdir(parents=True, exist_ok=True)
    CHOSEN_EDITION.write_text(f"{edition}\n")


def switch_to(edition):
    if edition == "classic":
        start_classic()
        choose("classic")
        return
    try:
        start_blood()
    except (RuntimeError, OSError, subprocess.CalledProcessError):
        start_classic()
        raise
    choose("blood")


def show_history(query):
    print("Blood Hex", flush=True)
    subprocess.run(
        [BLOOD_HEX, "--history", *([query] if query else []), "--db", str(BLOOD_DATABASE)],
        check=True,
    )
    print("\nHex 3.9.1", flush=True)
    subprocess.run(
        [CLASSIC_HEX, "history", *(["--search", query] if query else [])],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(
        prog="hex-edition",
        description="Choose which Hex takes dictation, Blood Hex or classic 3.9.1, and read what both kept.",
    )
    commands = parser.add_subparsers(dest="requested", required=True)
    for edition in EXECUTABLES:
        commands.add_parser(edition, help=f"switch to {edition} Hex and remember it")
    commands.add_parser("start", help="open the remembered edition")
    commands.add_parser("status", help="show the chosen and the running edition")
    history = commands.add_parser(
        "history", help="read the dictations both editions kept, whichever one runs"
    )
    history.add_argument("query", nargs="?", help="words to search for")
    arguments = parser.parse_args()
    requested = arguments.requested
    if requested == "history":
        show_history(arguments.query)
        return
    if requested == "status":
        running = [
            name for name, executable in EXECUTABLES.items() if is_running(executable)
        ]
        print(f"chosen: {chosen_edition()}, running: {', '.join(running) or 'none'}")
        return
    edition = chosen_edition() if requested == "start" else requested
    if requested == "start" and is_running(EXECUTABLES[edition]):
        if edition == "classic":
            return
        keep_speech_model_when_macos_reopens_blood()
        if blood_uses_chosen_speech_model():
            return
    switch_to(edition)
    print(f"Dictation now runs on {edition} Hex.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as failure:
        print(f"hex-edition: {failure}", file=sys.stderr)
        sys.exit(1)
