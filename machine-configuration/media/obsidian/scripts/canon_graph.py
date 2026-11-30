from collections import defaultdict
import json
from pathlib import Path
import tempfile
from canon_records import COLLECTION, InvalidCanon, normalized
from canon_source import copy_for_graph, run, unpack_published
from canon_validation import load_collection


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


def traverse_links(graph, record_id, depth):
    visited, frontier, links = {record_id}, {record_id}, []
    for _ in range(depth):
        following = set()
        for origin in sorted(frontier):
            for relation, end in sorted(graph.get(origin, set())):
                links.append({"from": origin, "relation": relation, "to": end})
                if end not in visited:
                    following.add(end)
        visited.update(following)
        frontier = following
    return links, sorted(visited - {record_id})


def lookup_response(revision, matches, approved, directory, depth):
    if len(matches) != 1:
        return {
            "revision": revision,
            "status": "ambiguous" if matches else "not_found",
            "candidates": [public_record(record, excerpt=False) for record in matches],
        }, 2
    match = matches[0]
    approved = {
        key: value for key, value in approved.items() if value.scope == match.scope
    }
    graph = verified_links(directory, approved) if depth else {}
    links, related = traverse_links(graph, match.record_id, depth)
    return {
        "revision": revision,
        "status": "found",
        "record": public_record(match),
        "links": links,
        "related": [public_record(approved[key]) for key in related],
    }, 0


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
        return lookup_response(revision, matches, approved, root, depth)
