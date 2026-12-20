"""Deterministic, overlap-aware text chunking."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Chunk:
    index: int
    text: str
    start_offset: int
    end_offset: int


def chunk_text(text: str, *, chunk_size: int = 1200, overlap: int = 160) -> list[Chunk]:
    """Split text while retaining exact source character offsets."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")
    if not text:
        return []
    chunks: list[Chunk] = []
    start = 0
    while start < len(text):
        hard_end = min(start + chunk_size, len(text))
        end = hard_end
        if hard_end < len(text):
            floor = start + max(1, chunk_size // 2)
            boundary = max(
                text.rfind("\\n\\n", floor, hard_end),
                text.rfind("\\n", floor, hard_end),
                text.rfind(" ", floor, hard_end),
            )
            if boundary > start:
                end = boundary + (2 if text[boundary:boundary + 2] == "\\n\\n" else 1)
        piece = text[start:end]
        if piece.strip():
            chunks.append(Chunk(len(chunks), piece, start, end))
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks
