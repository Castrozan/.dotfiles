from itertools import product
from pathlib import Path
import sys

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import canon


def make_note(
    root,
    identifier,
    kind="Definition",
    status="accepted",
    scope="work",
    title=None,
    body="A definition.",
    **metadata,
):
    result = root / f"{identifier}.md"
    result.parent.mkdir(parents=True, exist_ok=True)
    fields = {
        "type": ["reference", kind],
        "record_id": identifier,
        "title": title or identifier,
        "scope": scope,
        "status": status,
        "provenance": "Test author",
        **metadata,
    }
    result.write_text(f"---\n{yaml.safe_dump(fields)}---\n# {identifier}\n\n{body}\n")
    return result


@pytest.fixture
def collection(tmp_path):
    (tmp_path / "Types").mkdir()
    (tmp_path / "Types" / "Canon.md").write_text("# Types\n")
    (tmp_path / "index.md").write_text("# Index\n")
    make_note(tmp_path, "home")
    return tmp_path


@pytest.mark.parametrize(
    "source_status,target_status", product(sorted(canon.STATUSES), repeat=2)
)
def test_accepted_records_require_accepted_evidence(
    collection, source_status, target_status
):
    make_note(
        collection,
        "rule",
        "Axiom",
        status=source_status,
        body="- justified_by:: [[proof]]",
    )
    make_note(collection, "proof", "Evidence", status=target_status)
    if source_status == "accepted" and target_status != "accepted":
        with pytest.raises(canon.InvalidCanon, match="cannot depend"):
            canon.load_collection(collection)
    else:
        assert "rule" in canon.load_collection(collection)


def test_duplicate_names_rejected_within_scope(collection):
    make_note(collection, "duplicate", title="  HOME ")
    with pytest.raises(canon.InvalidCanon, match="duplicate phrase"):
        canon.load_collection(collection)
    make_note(collection, "duplicate", title="HOME", scope="other")
    assert len(canon.load_collection(collection)) == 2


def test_frontmatter_relationship_rejected(collection):
    make_note(collection, "definition", opposite="[[home]]")
    with pytest.raises(canon.InvalidCanon, match="belong in the Markdown body"):
        canon.load_collection(collection)


def test_opposite_must_resolve_and_be_reciprocal(collection):
    make_note(collection, "contrast", body="- opposite:: [[missing]]")
    with pytest.raises(canon.InvalidCanon, match="missing or self"):
        canon.load_collection(collection)
    make_note(collection, "contrast", body="- opposite:: [[home]]")
    with pytest.raises(canon.InvalidCanon, match="requires reciprocal"):
        canon.load_collection(collection)
    make_note(collection, "home", body="- opposite:: [[contrast]]")
    assert set(canon.load_collection(collection)) == {"home", "contrast"}


def test_fenced_edge_examples_are_not_asserted(collection):
    make_note(
        collection,
        "example",
        body=f"{chr(96) * 3}md\n- depends_on:: [[missing]]\n{chr(96) * 3}",
    )
    assert not canon.load_collection(collection)["example"].edges
