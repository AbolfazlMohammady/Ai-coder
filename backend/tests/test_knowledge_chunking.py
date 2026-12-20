from app.knowledge.chunking import chunk_text


def test_chunks_preserve_source_offsets_and_overlap():
    text = "intro\n\n" + ("alpha beta gamma " * 20) + "\nend"
    chunks = chunk_text(text, chunk_size=70, overlap=10)
    assert chunks
    assert chunks[0].start_offset == 0
    assert chunks[-1].end_offset == len(text)
    assert all(len(item.text) <= 70 for item in chunks)
    assert all(text[item.start_offset:item.end_offset] == item.text for item in chunks)
    assert all(left.end_offset > right.start_offset for left, right in zip(chunks, chunks[1:]))


def test_empty_text_returns_empty_list():
    assert chunk_text("") == []


def test_invalid_overlap_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        chunk_text("text", chunk_size=10, overlap=10)
