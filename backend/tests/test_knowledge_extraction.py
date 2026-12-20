import json

import pytest

from app.knowledge.extraction import FileProcessingError, extract_file


def test_extracts_text_and_hashes_source():
    result = extract_file("notes.txt", b"hello\nworld", media_type="text/plain")
    assert result.text == "hello\nworld"
    assert result.metadata.filename == "notes.txt"
    assert len(result.metadata.sha256) == 64


def test_json_is_validated_and_pretty_printed():
    result = extract_file("data.json", b'{"ok":true}', media_type="application/json")
    assert json.loads(result.text) == {"ok": True}
    with pytest.raises(FileProcessingError, match="Invalid JSON"):
        extract_file("bad.json", b"{bad", media_type="application/json")


def test_filename_is_reduced_to_basename():
    result = extract_file("../../safe.txt", b"content", media_type="text/plain")
    assert result.metadata.filename == "safe.txt"


def test_rejects_empty_and_oversized_file():
    with pytest.raises(FileProcessingError, match="Empty"):
        extract_file("empty.txt", b"")
    with pytest.raises(FileProcessingError, match="25 MiB"):
        extract_file("large.txt", b"x" * (25 * 1024 * 1024 + 1))


def test_image_requires_actual_vision_adapter():
    with pytest.raises(FileProcessingError, match="vision-capable"):
        extract_file("screen.png", b"not-image", media_type="image/png")


def test_unsupported_format_is_rejected():
    with pytest.raises(FileProcessingError, match="Unsupported"):
        extract_file("malware.exe", b"payload", media_type="application/octet-stream")
