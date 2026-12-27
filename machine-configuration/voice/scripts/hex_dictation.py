import argparse
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

CLASSIC_HEX = "/Applications/Hex.app/Contents/MacOS/hex"
BLOOD_HEX = "/Applications/Blood Hex.app/Contents/MacOS/blood-hex"
BLOOD_HEX_HOME = Path.home() / ".blood-hex"
BLOOD_HEX_SOCKET = BLOOD_HEX_HOME / "ctl.sock"
HEARD_NO_SPEECH = 4
LONGEST_TRANSCRIPTION_SECONDS = 70
POLL_SECONDS = 0.03
SAVE_CLIPBOARD = """
ObjC.import('AppKit');
const board = $.NSPasteboard.generalPasteboard;
const items = ObjC.unwrap(board.pasteboardItems) || [];
JSON.stringify(items.map(item => Object.fromEntries(ObjC.unwrap(item.types).map(type => {
  const data = item.dataForType(type);
  return [ObjC.unwrap(type), data.isNil() ? '' : ObjC.unwrap(data.base64EncodedStringWithOptions(0))];
}))));
"""
RESTORE_CLIPBOARD = """
ObjC.import('AppKit');
ObjC.import('Foundation');
const input = $.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;
const saved = JSON.parse(ObjC.unwrap($.NSString.alloc.initWithDataEncoding(input, $.NSUTF8StringEncoding)));
const board = $.NSPasteboard.generalPasteboard;
board.clearContents;
board.writeObjects($(saved.map(types => {
  const item = $.NSPasteboardItem.alloc.init;
  for (const [type, data] of Object.entries(types))
    item.setDataForType($.NSData.alloc.initWithBase64EncodedStringOptions(data, 0), type);
  return item;
})));
"""


def ask_blood_hex(command):
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(5)
        connection.connect(str(BLOOD_HEX_SOCKET))
        connection.sendall(f"{command}\n".encode())
        reply = b""
        while chunk := connection.recv(65536):
            reply += chunk
    text = reply.decode().strip()
    if text.startswith("err"):
        raise RuntimeError(f"Blood Hex refused `{command}`: {text}")
    return text


def blood_hex_is_running():
    try:
        ask_blood_hex("state")
    except OSError:
        return False
    return True


def latest_transcript():
    environment = {**os.environ, "BLOOD_HEX_HOME": str(BLOOD_HEX_HOME)}
    history = subprocess.run(
        [BLOOD_HEX, "api", "history-json"],
        capture_output=True,
        text=True,
        check=True,
        env=environment,
    ).stdout
    return max(
        json.loads(history)["entries"],
        key=lambda entry: entry["id"],
        default={"id": 0, "final_text": ""},
    )


def current_mode():
    fields = ask_blood_hex("state").split()
    return next(
        field.removeprefix("mode=") for field in fields if field.startswith("mode=")
    )


def wait_until_transcribed():
    deadline = time.monotonic() + LONGEST_TRANSCRIPTION_SECONDS
    while current_mode() != "hidden":
        if time.monotonic() > deadline:
            raise RuntimeError("Blood Hex did not finish transcribing")
        time.sleep(POLL_SECONDS)


def run_clipboard_script(script, saved_clipboard=None):
    return subprocess.run(
        ["/usr/bin/osascript", "-l", "JavaScript", "-e", script],
        input=saved_clipboard,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def stop_and_print():
    if current_mode() == "hidden":
        return HEARD_NO_SPEECH
    previous = latest_transcript()["id"]
    clipboard = run_clipboard_script(SAVE_CLIPBOARD)
    ask_blood_hex("set copy_only true")
    try:
        ask_blood_hex("stop")
        wait_until_transcribed()
        transcript = latest_transcript()
    finally:
        ask_blood_hex("set copy_only false")
        run_clipboard_script(RESTORE_CLIPBOARD, clipboard)
    if transcript["id"] == previous or not transcript["final_text"].strip():
        return HEARD_NO_SPEECH
    print(transcript["final_text"])
    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="hex-dictation", description="Drive dictation in whichever Hex is running."
    )
    parser.add_argument("action", choices=["start", "stop", "cancel"])
    parser.add_argument(
        "--print", action="store_true", help="with stop, print instead of pasting"
    )
    arguments = parser.parse_args()
    if not blood_hex_is_running():
        printing = ["--print"] if arguments.print else []
        os.execv(CLASSIC_HEX, [CLASSIC_HEX, "dictation", arguments.action, *printing])
    if arguments.action == "stop" and arguments.print:
        return stop_and_print()
    ask_blood_hex(arguments.action)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError, subprocess.CalledProcessError) as failure:
        print(f"hex-dictation: {failure}", file=sys.stderr)
        sys.exit(1)
