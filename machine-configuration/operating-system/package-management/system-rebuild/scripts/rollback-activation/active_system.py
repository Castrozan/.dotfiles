import hashlib
import json
import re
from pathlib import Path

CURRENT_SYSTEM = Path("/run/current-system")
RECORD = Path("/var/db/dotfiles-activation/active-system.json")
STORE_PATH = re.compile(rb"/nix/store/[a-z0-9]{32}-[^\s\"'\\;:,()<>|&$`{}\[\]=]+")
CHECKOUT_PATH = re.compile(
    rb"/(?:Users|home)/[^/\s]+/\.dotfiles/(?!\.git\b)[^\s\"'\\;:,()<>|&$`{}\[\]=]+"
)
LARGEST_SCRIPT_BYTES = 1_000_000


def script_content(path):
    try:
        if not path.is_file() or path.stat().st_size > LARGEST_SCRIPT_BYTES:
            return b""
        content = path.read_bytes()
    except OSError:
        return b""
    return b"" if b"\0" in content else content


def checkout_paths_reached_from(script):
    pending, visited, checkout_paths = [script], set(), set()
    while pending:
        content = script_content(pending.pop())
        checkout_paths.update(CHECKOUT_PATH.findall(content))
        for reference in set(STORE_PATH.findall(content)) - visited:
            visited.add(reference)
            pending.append(Path(reference.decode()))
    return sorted(Path(path.decode()) for path in checkout_paths)


def files_loaded_with(path):
    if path.is_dir():
        candidates = path.rglob("*")
    else:
        candidates = path.parent.glob("*")
    return sorted(
        candidate
        for candidate in candidates
        if candidate.is_file() and "__pycache__" not in candidate.parts
    )


def content_when_readable(file):
    try:
        return file.read_bytes()
    except OSError:
        return b""


def activation_fingerprint(closure):
    digest = hashlib.sha256(str(Path(closure).resolve()).encode())
    for checkout_path in checkout_paths_reached_from(Path(closure) / "activate"):
        for file in files_loaded_with(checkout_path):
            digest.update(str(file).encode())
            digest.update(content_when_readable(file))
    return digest.hexdigest()


def is_already_active(profile_path, closure):
    try:
        recorded = json.loads(RECORD.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    return (
        Path(profile_path).resolve() == Path(closure).resolve()
        and recorded["system"] == str(CURRENT_SYSTEM.resolve())
        and recorded["fingerprint"] == activation_fingerprint(closure)
    )


def forget_active_system():
    RECORD.unlink(missing_ok=True)


def record_active_system(fingerprint):
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    RECORD.write_text(
        json.dumps(
            {"system": str(CURRENT_SYSTEM.resolve()), "fingerprint": fingerprint}
        )
    )
