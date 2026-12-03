import codecs
import re
from dataclasses import dataclass

PASTE_START = "\x1b[200~"
PASTE_END = "\x1b[201~"
ESCAPE_SEQUENCE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z~]|\x1bO[A-Za-z]")
SEQUENCE_KEYS = {
    "A": "up",
    "B": "down",
    "C": "right",
    "D": "left",
    "H": "home",
    "F": "end",
    "Z": "shift+tab",
    "1~": "home",
    "3~": "delete",
    "4~": "end",
    "5~": "pageup",
    "6~": "pagedown",
}
CONTROL_KEYS = {
    "\r": "enter",
    "\n": "enter",
    "\t": "tab",
    "\x7f": "backspace",
    "\x08": "backspace",
}


@dataclass(frozen=True)
class Action:
    kind: str
    value: str


def sequence_key(sequence):
    if sequence.startswith("\x1bO"):
        return SEQUENCE_KEYS.get(sequence[2:])
    final = sequence[-1]
    if final == "~":
        return SEQUENCE_KEYS.get(sequence[2:-1].split(";")[0] + "~")
    return SEQUENCE_KEYS.get(final)


def control_key(character):
    if character in CONTROL_KEYS:
        return CONTROL_KEYS[character]
    code = ord(character)
    if 1 <= code <= 26:
        return "ctrl+" + chr(code + 96)
    return None


def merge_text(actions):
    merged = []
    for action in actions:
        if merged and action.kind == "text" and merged[-1].kind == "text":
            merged[-1] = Action("text", merged[-1].value + action.value)
        else:
            merged.append(action)
    return merged


def decode_text(text):
    actions = []
    position = 0
    while position < len(text):
        if text.startswith(PASTE_START, position):
            end = text.find(PASTE_END, position)
            stop = len(text) if end == -1 else end
            actions.append(Action("text", text[position + len(PASTE_START) : stop]))
            position = len(text) if end == -1 else end + len(PASTE_END)
            continue
        character = text[position]
        if character == "\x1b":
            match = ESCAPE_SEQUENCE.match(text, position)
            if match:
                key = sequence_key(match.group())
                if key:
                    actions.append(Action("key", key))
                position = match.end()
            elif position + 1 < len(text) and text[position + 1].isprintable():
                actions.append(Action("key", "alt+" + text[position + 1]))
                position += 2
            else:
                actions.append(Action("key", "esc"))
                position += 1
            continue
        key = control_key(character)
        if key:
            actions.append(Action("key", key))
        elif character.isprintable():
            actions.append(Action("text", character))
        position += 1
    return merge_text(actions)


class InputDecoder:
    def __init__(self):
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="ignore")

    def feed(self, data):
        return decode_text(self.decoder.decode(data))
