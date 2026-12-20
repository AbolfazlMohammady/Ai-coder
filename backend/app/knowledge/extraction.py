"""Bounded text extraction for common office, text and image formats."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import mimetypes
import zipfile
from pathlib import PurePath

from app.knowledge.types import SourceMetadata, TextDocument, VisionAdapter, VisionRequest

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_TEXT_CHARS = 5_000_000
MAX_ARCHIVE_MEMBERS = 2_000
MAX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
TEXT_EXTENSIONS = {
    ".txt", ".md", ".markdown", ".py", ".js", ".jsx", ".ts", ".tsx", ".json",
    ".yaml", ".yml", ".toml", ".ini", ".sql", ".html", ".css", ".sh", ".go",
    ".rs", ".java", ".c", ".cpp", ".h", ".hpp", ".php", ".rb", ".swift", ".kt",
}
IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif", "image/bmp"}


class FileProcessingError(ValueError):
    """Raised when an upload is unsafe or cannot be parsed."""


def _safe_zip(data: bytes) -> zipfile.ZipFile:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise FileProcessingError("Invalid office document archive") from exc
    members = archive.infolist()
    if len(members) > MAX_ARCHIVE_MEMBERS or sum(m.file_size for m in members) > MAX_UNCOMPRESSED_BYTES:
        archive.close()
        raise FileProcessingError("Office archive exceeds extraction limits")
    return archive


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise FileProcessingError("Text file encoding is not supported")


def _docx(data: bytes) -> str:
    with _safe_zip(data) as archive:
        try:
            xml = archive.read("word/document.xml")
        except KeyError as exc:
            raise FileProcessingError("DOCX document body is missing") from exc
    try:
        from defusedxml.ElementTree import fromstring
    except ImportError as exc:
        raise FileProcessingError("DOCX parser requires defusedxml") from exc
    root = fromstring(xml)
    parts = []
    for element in root.iter():
        if element.tag.endswith("}t") and element.text:
            parts.append(element.text)
        elif element.tag.endswith("}p"):
            parts.append("\\n")
    return "".join(parts)


def _xlsx(data: bytes) -> str:
    try:
        import openpyxl
    except ImportError as exc:
        raise FileProcessingError("XLSX parser requires openpyxl") from exc
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise FileProcessingError("Invalid XLSX workbook") from exc
    lines = []
    try:
        for sheet in workbook.worksheets:
            lines.append(f"[Sheet: {sheet.title}]")
            for row in sheet.iter_rows(values_only=True):
                values = ["" if item is None else str(item) for item in row]
                if any(values):
                    lines.append("\\t".join(values))
    finally:
        workbook.close()
    return "\\n".join(lines)


def _pdf(data: bytes) -> tuple[str, int]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise FileProcessingError("PDF parser requires pypdf") from exc
    try:
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise FileProcessingError("Encrypted PDFs are not supported")
        pages = [page.extract_text() or "" for page in reader.pages]
    except FileProcessingError:
        raise
    except Exception as exc:
        raise FileProcessingError("Invalid or unsupported PDF") from exc
    return "\\n\\n".join(pages), len(pages)


def _metadata(filename: str, data: bytes, media_type: str) -> SourceMetadata:
    return SourceMetadata(
        filename=filename,
        media_type=media_type,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
    )


def extract_file(
    filename: str,
    data: bytes,
    *,
    media_type: str | None = None,
    vision_adapter: VisionAdapter | None = None,
) -> TextDocument:
    """Extract text; content is never executed and image bytes need a VLM adapter."""
    safe_name = PurePath(filename.replace("\\\\", "/")).name
    if not safe_name or safe_name in {".", ".."}:
        raise FileProcessingError("A valid filename is required")
    if not data:
        raise FileProcessingError("Empty files are not accepted")
    if len(data) > MAX_UPLOAD_BYTES:
        raise FileProcessingError("File exceeds the 25 MiB upload limit")
    suffix = PurePath(safe_name).suffix.lower()
    guessed, _ = mimetypes.guess_type(safe_name)
    detected_type = (media_type or guessed or "application/octet-stream").split(";")[0].strip().lower()
    metadata = _metadata(safe_name, data, detected_type)
    page_count = None
    if suffix == ".pdf" or detected_type == "application/pdf":
        text, page_count = _pdf(data)
    elif suffix == ".docx":
        text = _docx(data)
    elif suffix == ".xlsx":
        text = _xlsx(data)
    elif suffix == ".csv":
        try:
            text = "\\n".join("\\t".join(row) for row in csv.reader(io.StringIO(_decode(data))))
        except csv.Error as exc:
            raise FileProcessingError("Invalid CSV file") from exc
    elif suffix in TEXT_EXTENSIONS:
        text = _decode(data)
        if suffix == ".json":
            try:
                text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
            except json.JSONDecodeError as exc:
                raise FileProcessingError("Invalid JSON file") from exc
    elif detected_type in IMAGE_MIME_TYPES:
        if vision_adapter is None:
            raise FileProcessingError("Image understanding requires a configured vision-capable adapter")
        raise FileProcessingError("Call extract_image_with_vision() with the async adapter")
    else:
        raise FileProcessingError(f"Unsupported file format: {suffix or detected_type}")
    if len(text) > MAX_TEXT_CHARS:
        raise FileProcessingError("Extracted text exceeds the 5,000,000 character limit")
    warnings = ("No extractable text found; scanned documents require OCR.",) if not text.strip() else ()
    return TextDocument(text, metadata, page_count, warnings)


async def extract_image_with_vision(
    filename: str,
    data: bytes,
    *,
    media_type: str,
    vision_adapter: VisionAdapter,
    prompt: str = "Describe the image accurately for retrieval. Distinguish visible facts from uncertainty.",
) -> TextDocument:
    safe_name = PurePath(filename.replace("\\\\", "/")).name
    normalized = media_type.split(";")[0].strip().lower()
    if not safe_name or not data or len(data) > MAX_UPLOAD_BYTES:
        raise FileProcessingError("Invalid image upload")
    if normalized not in IMAGE_MIME_TYPES:
        raise FileProcessingError("Unsupported image MIME type")
    metadata = _metadata(safe_name, data, normalized)
    result = await vision_adapter.describe(
        VisionRequest(metadata.sha256, normalized, data, prompt)
    )
    if not result.text.strip():
        raise FileProcessingError("Vision model returned no description")
    return TextDocument(
        result.text[:MAX_TEXT_CHARS],
        metadata,
        warnings=(f"Image description generated by model {result.model_id}.",),
    )
