from operator import attrgetter
from pathlib import Path

import yaml

from canon_records import InvalidCanon, load_record, normalized
from canon_relations import check_relations


def is_record(path, root):
    relative = path.relative_to(root)
    return (
        path.is_file() and relative != Path("index.md") and relative.parts[0] != "Types"
    )


def collect_record(path, root, records):
    if path.is_symlink():
        raise InvalidCanon("symlinks are not allowed")
    if not is_record(path, root):
        return
    if path.suffix != ".md":
        raise InvalidCanon("expected a Markdown record")
    record = load_record(path, root)
    if record.record_id in records:
        raise InvalidCanon(f"duplicate record ID {record.record_id}")
    records[record.record_id] = record


def read_collection(root):
    records, errors = {}, []
    for path in sorted(root.rglob("*")):
        try:
            collect_record(path, root, records)
        except (InvalidCanon, yaml.YAMLError) as error:
            errors.append(f"{path.relative_to(root)}: {error}")
    return records, errors


def accepted_definitions(records):
    return (
        record
        for record in records.values()
        if (record.status, record.kind) == ("accepted", "Definition")
    )


def unique_phrases(records):
    terms, errors = {}, []
    for record in accepted_definitions(records):
        for phrase in (record.title, *record.aliases, *record.forbidden_aliases):
            key = record.scope, normalized(phrase)
            if key in terms:
                errors.append(
                    f"{record.path}: duplicate phrase {phrase!r} in {record.scope}: {terms[key]}"
                )
            terms[key] = record.record_id
    return errors


def require_collection_files(root):
    required = [root / "index.md", root / "Types" / "Canon.md"]
    if not all(map(Path.is_file, required)):
        raise InvalidCanon("collection requires index.md and Types/Canon.md")


def acceptance_errors(records):
    if "accepted" in map(attrgetter("status"), records.values()):
        return []
    return ["collection has no accepted records"]


def load_collection(root):
    require_collection_files(root)
    records, errors = read_collection(root)
    errors.extend(acceptance_errors(records))
    errors.extend(unique_phrases(records))
    errors.extend(check_relations(records))
    if errors:
        raise InvalidCanon("\n".join(errors))
    return records
