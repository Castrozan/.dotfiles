import argparse
from collections import defaultdict
from dataclasses import dataclass
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import unicodedata

import yaml

COLLECTION = Path("Second Brain/Inspiration/Declared Knowledge")
PUBLISHED_REF = "refs/remotes/origin/master"
KINDS = {"Definition", "Axiom", "Evidence", "Decision"}
STATUSES = {"accepted", "draft", "superseded"}
RELATIONS = {"opposite", "justified_by", "depends_on", "supersedes"}
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
EDGE = re.compile(rf"^\s*-\s+({'|'.join(sorted(RELATIONS))})::\s+\[\[({SLUG})\]\]\s*$")
EDGE_START = re.compile(rf"^\s*-\s+({'|'.join(sorted(RELATIONS))})::")
FENCE = re.compile(r"^\s{0,3}(\x60{3,}|~{3,})(.*)$")


class InvalidCanon(Exception):
    pass


@dataclass(frozen=True)
class Record:
    record_id: str
    kind: str
    scope: str
    status: str
    title: str
    provenance: str
    aliases: tuple
    forbidden_aliases: tuple
    body: str
    edges: tuple
    path: Path


class UniqueMetadataLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep=deep)
        if len(result) != len(node.value):
            raise yaml.YAMLError("duplicate frontmatter key")
        return result


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def text_field(metadata, field):
    value = metadata.get(field)
    if not isinstance(value, str) or not value.strip():
        raise InvalidCanon(f"{field} must be nonempty text")
    return value


def phrase_list(metadata, field):
    value = metadata.get(field, [])
    if not isinstance(value, list) or any(
        not isinstance(word, str) or not normalized(word) for word in value
    ):
        raise InvalidCanon(f"{field} must contain only nonempty phrases")
    return tuple(value)


def body_edges(body):
    edges = []
    fence = None
    for line in body.splitlines():
        marker = FENCE.match(line)
        if marker:
            symbol, tail = marker.groups()
            if fence is None:
                fence = symbol
            elif (
                symbol[0] == fence[0] and len(symbol) >= len(fence) and not tail.strip()
            ):
                fence = None
            continue
        if fence or not EDGE_START.match(line):
            continue
        match = EDGE.fullmatch(line)
        if not match:
            raise InvalidCanon(f"invalid typed edge {line.strip()!r}")
        edges.append(match.groups())
    if len(edges) != len(set(edges)):
        raise InvalidCanon("duplicate typed edge")
    return tuple(edges)


def load_record(path, root):
    match = re.fullmatch(r"---\r?\n(.*?)\r?\n---\r?\n(.*)", path.read_text(), re.S)
    if not match:
        raise InvalidCanon("expected YAML frontmatter followed by a record body")
    metadata = yaml.load(match[1], Loader=UniqueMetadataLoader)
    if not isinstance(metadata, dict):
        raise InvalidCanon("frontmatter must be a mapping")
    body = match[2].strip()
    if not re.search(r"^# \S", body, re.M):
        raise InvalidCanon("record body must have a level-one heading")
    graph_types = metadata.get("type")
    if (
        not isinstance(graph_types, list)
        or len(graph_types) != 2
        or graph_types[0] != "reference"
        or not isinstance(graph_types[1], str)
        or graph_types[1] not in KINDS
    ):
        raise InvalidCanon(
            "type must be [reference, Definition|Axiom|Evidence|Decision]"
        )
    record_id = text_field(metadata, "record_id")
    scope = text_field(metadata, "scope")
    status = text_field(metadata, "status")
    if not re.fullmatch(SLUG, record_id) or record_id != path.stem:
        raise InvalidCanon("record_id must be a kebab-case slug matching the filename")
    if not re.fullmatch(SLUG, scope) or status not in STATUSES:
        raise InvalidCanon("invalid scope or status")
    if RELATIONS.intersection(metadata):
        raise InvalidCanon("typed edges belong in the Markdown body")
    aliases = phrase_list(metadata, "aliases")
    forbidden_aliases = phrase_list(metadata, "forbidden_aliases")
    if graph_types[1] != "Definition" and (aliases or forbidden_aliases):
        raise InvalidCanon("alias fields are only allowed on definitions")
    return Record(
        record_id,
        graph_types[1],
        scope,
        status,
        text_field(metadata, "title"),
        text_field(metadata, "provenance"),
        aliases,
        forbidden_aliases,
        body,
        body_edges(body),
        path.relative_to(root),
    )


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


def copy_for_graph(source, destination, records=None):
    for path in sorted(source.rglob("*.md")):
        relative = path.relative_to(source)
        if records is not None and (
            relative == Path("index.md") or relative.parts[0] == "Types"
        ):
            continue
        if records is not None and path.stem not in records:
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())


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
            if entry.isdir():
                continue
            path = Path(entry.name).relative_to(COLLECTION)
            if not entry.isfile() or path.is_absolute() or ".." in path.parts:
                raise InvalidCanon(f"invalid entry in published canon: {entry.name}")
            target = destination / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(entries.extractfile(entry).read())
    return revision


def selected_records(query, records, directory):
    term = normalized(query)
    if not term:
        raise InvalidCanon("lookup query must be nonempty")
    exact = [
        record
        for record in records.values()
        if term
        in {
            normalized(word)
            for word in (
                record.record_id,
                record.title,
                *record.aliases,
                *record.forbidden_aliases,
            )
        }
    ]
    if exact:
        return exact
    response = json.loads(
        run(["tg", "search", query, "--json", "--limit", "12"], directory)
    )
    selected = dict.fromkeys(Path(hit["file"]).stem for hit in response["hits"])
    return [records[key] for key in selected if key in records]


def verified_links(directory, records):
    statement = "MATCH (source)-[relation]->(target) RETURN source.path, type(relation), target.path"
    result = json.loads(run(["tg", "cypher", "--json", statement], directory))
    edges = defaultdict(set)
    for source, kind, target in result["rows"]:
        start, end = (Path(value.split("#", 1)[0]).stem for value in (source, target))
        if start in records and end in records and (kind, end) in records[start].edges:
            edges[start].add((kind, end))
    return edges


def public_record(record, excerpt=True):
    summary = {
        "id": record.record_id,
        "type": record.kind,
        "scope": record.scope,
        "title": record.title,
        "path": str(COLLECTION / record.path),
    }
    if excerpt:
        summary.update(provenance=record.provenance, body=record.body)
    return summary


def lookup(vault, query, scope, depth):
    with tempfile.TemporaryDirectory(prefix="canon-") as temporary:
        root = Path(temporary)
        published = root / "published"
        revision = unpack_published(vault, published)
        approved = {
            key: value
            for key, value in load_collection(published).items()
            if value.status == "accepted" and (scope is None or value.scope == scope)
        }
        if not approved:
            return {"revision": revision, "status": "not_found", "candidates": []}, 2
        copy_for_graph(published, root / "tg.md", approved)
        matches = selected_records(query, approved, root)
        if len(matches) != 1:
            return {
                "revision": revision,
                "status": "ambiguous" if matches else "not_found",
                "candidates": [
                    public_record(record, excerpt=False) for record in matches
                ],
            }, 2
        match = matches[0]
        approved = {
            key: value for key, value in approved.items() if value.scope == match.scope
        }
        graph = verified_links(root, approved) if depth else {}
        visited, frontier, links = {match.record_id}, {match.record_id}, []
        for _ in range(depth):
            following = set()
            for origin in sorted(frontier):
                for relation, end in sorted(graph.get(origin, set())):
                    links.append({"from": origin, "relation": relation, "to": end})
                    if end not in visited:
                        following.add(end)
            visited.update(following)
            frontier = following
        return {
            "revision": revision,
            "status": "found",
            "record": public_record(match),
            "links": links,
            "related": [
                public_record(approved[key])
                for key in sorted(visited - {match.record_id})
            ],
        }, 0


def check(vault):
    source = vault / COLLECTION
    records = load_collection(source)
    with tempfile.TemporaryDirectory(prefix="canon-check-") as temporary:
        root = Path(temporary)
        copy_for_graph(source, root / "tg.md")
        run(
            ["tg", "validate", "--vault", "tg.md", "--strict", "--frontmatter-edges"],
            root,
        )
    print(f"Validated {len(records)} canonical knowledge records.")


def lint(vault, filenames, scope):
    with tempfile.TemporaryDirectory(prefix="canon-lint-") as temporary:
        root = Path(temporary)
        unpack_published(vault, root / "published")
        rules = {
            re.escape(phrase).replace(r"\ ", " "): record.title
            for record in load_collection(root / "published").values()
            if record.status == "accepted" and (scope is None or scope == record.scope)
            for phrase in record.forbidden_aliases
        }
        if not rules:
            return
        style = root / "styles" / "Canon" / "Terms.yml"
        style.parent.mkdir(parents=True)
        style.write_text(
            yaml.safe_dump(
                {
                    "extends": "substitution",
                    "message": "Use %s instead of %s.",
                    "level": "error",
                    "ignorecase": True,
                    "swap": rules,
                }
            )
        )
        config = root / ".vale.ini"
        config.write_text(
            "StylesPath = styles\nMinAlertLevel = error\n[*.md]\nBasedOnStyles = Canon\n"
        )
        run(["vale", "--config", str(config), *map(str, filenames)], root)


def main():
    parser = argparse.ArgumentParser(prog="canon")
    parser.add_argument(
        "--vault",
        type=Path,
        default=Path(os.environ.get("OBSIDIAN_HOME") or (Path.home() / "vault")),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("refresh")
    search = commands.add_parser("lookup")
    search.add_argument("query")
    search.add_argument("--scope")
    search.add_argument("--depth", type=int, choices=range(3), default=2)
    prose = commands.add_parser("lint")
    prose.add_argument("files", nargs="+", type=Path)
    prose.add_argument("--scope", required=True)
    arguments = parser.parse_args()
    try:
        if arguments.command == "check":
            check(arguments.vault)
        elif arguments.command == "refresh":
            run(
                [
                    "git",
                    "fetch",
                    "--no-tags",
                    "origin",
                    f"refs/heads/master:{PUBLISHED_REF}",
                ],
                arguments.vault,
            )
        elif arguments.command == "lint":
            lint(
                arguments.vault,
                [path.resolve(strict=True) for path in arguments.files],
                arguments.scope,
            )
        else:
            result, status = lookup(
                arguments.vault, arguments.query, arguments.scope, arguments.depth
            )
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return status
    except (
        InvalidCanon,
        OSError,
        subprocess.TimeoutExpired,
        tarfile.TarError,
        ValueError,
    ) as error:
        print(f"canon: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
