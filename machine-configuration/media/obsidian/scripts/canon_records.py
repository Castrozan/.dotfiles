from dataclasses import dataclass
from pathlib import Path
import re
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
