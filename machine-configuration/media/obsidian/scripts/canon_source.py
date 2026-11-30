import io
import os
from pathlib import Path
import subprocess
import tarfile
from canon_records import COLLECTION, InvalidCanon, PUBLISHED_REF


def run(arguments, directory, timeout=45):
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("TG_", "OPENAI_"))
    }
    result = subprocess.run(
        arguments, cwd=directory, env=environment, capture_output=True, timeout=timeout
    )
    if result.returncode:
        raise InvalidCanon(
            (result.stdout + result.stderr).decode(errors="replace").strip()
            or f"{arguments[0]} failed"
        )
    return result.stdout


def belongs_to_graph(relative, records):
    return records is None or (
        relative != Path("index.md")
        and relative.parts[0] != "Types"
        and relative.stem in records
    )


def copy_for_graph(source, destination, records=None):
    for path in sorted(source.rglob("*.md")):
        relative = path.relative_to(source)
        if not belongs_to_graph(relative, records):
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())


def extract_published_entry(entries, entry, destination):
    path = Path(entry.name).relative_to(COLLECTION)
    if not entry.isfile() or path.is_absolute() or ".." in path.parts:
        raise InvalidCanon(f"invalid entry in published canon: {entry.name}")
    target = destination / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(entries.extractfile(entry).read())


def unpack_published(vault, destination):
    try:
        revision = (
            run(["git", "rev-parse", "--verify", f"{PUBLISHED_REF}^{{commit}}"], vault)
            .decode()
            .strip()
        )
        archive = run(["git", "archive", revision, "--", str(COLLECTION)], vault)
    except InvalidCanon as error:
        raise InvalidCanon(
            f"published canon unavailable, run canon refresh\n{error}"
        ) from error
    with tarfile.open(fileobj=io.BytesIO(archive)) as entries:
        for entry in entries:
            if not entry.isdir():
                extract_published_entry(entries, entry, destination)
    return revision
