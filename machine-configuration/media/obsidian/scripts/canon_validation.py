from pathlib import Path
import yaml
from canon_records import InvalidCanon, load_record, normalized


def check_relations(records):
    errors = []
    for record in records.values():
        for relation, target_id in record.edges:
            target = records.get(target_id)
            if not target or target_id == record.record_id:
                errors.append(
                    f"{record.record_id}: {relation} has missing or self-referencing target {target_id}"
                )
                continue
            if relation == "supersedes":
                if (record.kind, record.scope, "superseded") != (
                    target.kind,
                    target.scope,
                    target.status,
                ):
                    errors.append(
                        f"{record.record_id}: supersedes requires a superseded {record.kind} in {record.scope}"
                    )
                continue
            if record.status == "accepted" and target.status != "accepted":
                errors.append(
                    f"{record.record_id}: {relation} cannot depend on {target.status} record {target_id}"
                )
            if relation == "opposite" and (
                (record.kind, record.scope) != ("Definition", target.scope)
                or target.kind != "Definition"
                or ("opposite", record.record_id) not in target.edges
            ):
                errors.append(
                    f"{record.record_id}: opposite requires reciprocal definitions in the same scope"
                )
            if relation == "justified_by" and target.kind not in {"Evidence", "Axiom"}:
                errors.append(
                    f"{record.record_id}: justified_by requires Evidence or Axiom"
                )
    return errors


def load_collection(root):
    if not (root / "Types" / "Canon.md").is_file() or not (root / "index.md").is_file():
        raise InvalidCanon("collection requires index.md and Types/Canon.md")
    records = {}
    terms = {}
    wording = {}
    errors = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_symlink():
            errors.append(f"{relative}: symlinks are not allowed")
            continue
        if (
            path.is_dir()
            or relative == Path("index.md")
            or relative.parts[0] == "Types"
        ):
            continue
        if path.suffix != ".md":
            errors.append(f"{relative}: expected a Markdown record")
            continue
        try:
            record = load_record(path, root)
            if record.record_id in records:
                raise InvalidCanon(f"duplicate record ID {record.record_id}")
            records[record.record_id] = record
            if record.status == "accepted" and record.kind == "Definition":
                for phrase in (
                    record.title,
                    *record.aliases,
                    *record.forbidden_aliases,
                ):
                    key = record.scope, normalized(phrase)
                    if key in terms:
                        raise InvalidCanon(
                            f"duplicate phrase {phrase!r} in {record.scope}: {terms[key]}"
                        )
                    terms[key] = record.record_id
                for phrase in record.forbidden_aliases:
                    key = normalized(phrase)
                    if key in wording and wording[key] != record.title:
                        raise InvalidCanon(
                            f"conflicting canonical replacements for {phrase!r}"
                        )
                    wording[key] = record.title
        except (InvalidCanon, yaml.YAMLError) as error:
            errors.append(f"{relative}: {error}")
    if not any(record.status == "accepted" for record in records.values()):
        errors.append("collection has no accepted records")
    errors.extend(check_relations(records))
    if errors:
        raise InvalidCanon("\n".join(errors))
    return records
