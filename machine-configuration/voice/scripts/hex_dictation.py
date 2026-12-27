import argparse
import os
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

CLASSIC_HEX = "/Applications/Hex.app/Contents/MacOS/hex"
BLOOD_HEX_HOME = Path.home() / ".blood-hex"
BLOOD_HEX_SOCKET = BLOOD_HEX_HOME / "ctl.sock"
BLOOD_HEX_HISTORY = BLOOD_HEX_HOME / "history.sqlite"
HEARD_NO_SPEECH = 4
LONGEST_TRANSCRIPTION_SECONDS = 70
USUAL_TRANSCRIPTION_SECONDS = 1.5
POLL_SECONDS = 0.03
SAVE_CLIPBOARD = """
ObjC.import('AppKit');
const board = $.NSPasteboard.generalPasteboard;
const items = ObjC.unwrap(board.pasteboardItems) || [];
JSON.stringify({ changeCount: board.changeCount, items: items.map(item => Object.fromEntries(ObjC.unwrap(item.types).map(type => {
  const data = item.dataForType(type);
  return [ObjC.unwrap(type), data.isNil() ? '' : ObjC.unwrap(data.base64EncodedStringWithOptions(0))];
}))) });
"""
RESTORE_CLIPBOARD = """
ObjC.import('AppKit');
ObjC.import('Foundation');
const input = $.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;
const saved = JSON.parse(ObjC.unwrap($.NSString.alloc.initWithDataEncoding(input, $.NSUTF8StringEncoding)));
const board = $.NSPasteboard.generalPasteboard;
for (let wait = 0; wait < 100 && board.changeCount === saved.changeCount; wait++)
  $.NSThread.sleepForTimeInterval(0.01);
board.clearContents;
board.writeObjects($(saved.items.map(types => {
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


def latest_transcript():
    history = sqlite3.connect(f"file:{BLOOD_HEX_HISTORY}?mode=ro", uri=True)
    try:
        newest = history.execute(
            "select id, final_text from transcripts order by id desc limit 1"
        ).fetchone()
    finally:
        history.close()
    return newest or (0, "")


def current_mode():
    fields = ask_blood_hex("state").split()
    return next(
        field.removeprefix("mode=") for field in fields if field.startswith("mode=")
    )


def wait_for_transcript_after(previous):
    stopped = time.monotonic()
    while time.monotonic() - stopped < LONGEST_TRANSCRIPTION_SECONDS:
        identifier, text = latest_transcript()
        if identifier != previous:
            return text
        is_overdue = time.monotonic() - stopped > USUAL_TRANSCRIPTION_SECONDS
        if is_overdue and current_mode() == "hidden":
            identifier, text = latest_transcript()
            return text if identifier != previous else ""
        time.sleep(POLL_SECONDS)
    raise RuntimeError("Blood Hex did not finish transcribing")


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
    ask_blood_hex("set copy_only true")
    previous, _ = latest_transcript()
    clipboard = run_clipboard_script(SAVE_CLIPBOARD)
    ask_blood_hex("stop")
    text = wait_for_transcript_after(previous)
    if not text.strip():
        return HEARD_NO_SPEECH
    run_clipboard_script(RESTORE_CLIPBOARD, clipboard)
    print(text)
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
    try:
        if arguments.action == "stop" and arguments.print:
            return stop_and_print()
        ask_blood_hex(arguments.action)
        if arguments.action == "start":
            ask_blood_hex("set copy_only false")
        return 0
    except (FileNotFoundError, ConnectionRefusedError):
        printing = ["--print"] if arguments.print else []
        os.execv(CLASSIC_HEX, [CLASSIC_HEX, "dictation", arguments.action, *printing])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError, subprocess.CalledProcessError) as failure:
        print(f"hex-dictation: {failure}", file=sys.stderr)
        sys.exit(1)
