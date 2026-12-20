from datetime import datetime, timedelta, timezone

import pytest

from app.knowledge.retrieval import SearchDocument, cosine_similarity, hybrid_search


def make_doc(identifier, scope_id, text, *, embedding=None, expires_at=None):
    return SearchDocument(id=identifier, scope_type="project", scope_id=scope_id, text=text,
                          source_id=f"source-{identifier}", metadata={}, expires_at=expires_at,
                          embedding=embedding)


def test_retrieval_only_returns_exact_scope():
    docs = [make_doc("a", "project-1", "Django middleware request lifecycle"),
            make_doc("b", "project-2", "Django middleware request lifecycle"),
            make_doc("c", "project-1", "unrelated cooking recipe")]
    hits = hybrid_search("Django middleware", docs, scope_type="project", scope_id="project-1")
    assert [hit.document.id for hit in hits] == ["a"]


def test_expired_records_are_excluded():
    expired = datetime.now(timezone.utc) - timedelta(minutes=1)
    hits = hybrid_search("remember this", [make_doc("a", "p1", "remember this", expires_at=expired)],
                         scope_type="project", scope_id="p1")
    assert hits == []


def test_hybrid_scoring_uses_supplied_vectors():
    docs = [make_doc("a", "p1", "alpha", embedding=[1.0, 0.0]),
            make_doc("b", "p1", "beta", embedding=[0.0, 1.0])]
    hits = hybrid_search("semantic query", docs, scope_type="project", scope_id="p1",
                         query_embedding=[1.0, 0.0])
    assert hits[0].document.id == "a"
    assert hits[0].semantic_score is not None


def test_vector_dimensions_must_match():
    with pytest.raises(ValueError, match="dimensions"):
        cosine_similarity([1.0], [1.0, 2.0])


def test_scope_is_required():
    with pytest.raises(ValueError, match="scope_id"):
        hybrid_search("query", [], scope_type="project", scope_id="")
