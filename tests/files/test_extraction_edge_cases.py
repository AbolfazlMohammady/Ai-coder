from __future__ import annotations

import pytest

from app.knowledge.extraction import FileProcessingError, extract_file


def test_rejects_windows_path_traversal_and_preserves_safe_basename():
    result = extract_file(r"..\..\private\notes.txt", b"safe", media_type="text/plain")
    assert result.metadata.filename == "notes.txt"


def test_rejects_empty_file():
    with pytest.raises(FileProcessingError, match="Empty files"):
        extract_file("empty.txt", b"")


def test_rejects_mime_without_matching_supported_extension_or_image():
    with pytest.raises(FileProcessingError, match="Unsupported"):
        extract_file("payload.bin", b"hello", media_type="application/x-msdownload")


def test_rejects_malformed_office_archive():
    with pytest.raises(FileProcessingError, match="Invalid office document archive"):
        extract_file("broken.docx", b"not-a-zip")


def test_csv_extraction_uses_real_line_and_column_separators():
    result = extract_file("table.csv", b"name,role\\nAda,engineer", media_type="text/csv")
    assert result.text == "name\\trole\\nAda\\tengineer"


def test_empty_extraction_returns_warning():
    result = extract_file("empty-content.txt", b"   ", media_type="text/plain")
    assert result.text == "   "
    assert result.warnings
    assert "No extractable text" in result.warnings[0]


def test_rejects_invalid_json():
    with pytest.raises(FileProcessingError, match="Invalid JSON"):
        extract_file("broken.json", b"{bad", media_type="application/json")
