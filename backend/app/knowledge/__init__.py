"""Knowledge, memory and multimodal primitives."""
from app.knowledge.chunking import Chunk, chunk_text
from app.knowledge.extraction import FileProcessingError, extract_file
from app.knowledge.retrieval import RetrievalHit, hybrid_search

__all__ = ["Chunk", "FileProcessingError", "RetrievalHit", "chunk_text", "extract_file", "hybrid_search"]

# Register knowledge tables on the shared SQLAlchemy metadata when this package is imported.
from app.knowledge import models as _models  # noqa: F401
