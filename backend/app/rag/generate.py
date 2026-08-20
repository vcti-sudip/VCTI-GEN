from __future__ import annotations

from pathlib import Path
from typing import Any

from app.rag.indexer import documents_root, index_all_documents, index_document


def ingest_path(path: str, document_id: str | None = None, source: str | None = None) -> dict[str, Any] | list[dict[str, Any]]:
    """Incrementally index one canonical document or all canonical documents."""
    root = documents_root()
    source_path = Path(path).resolve()
    if source_path == root or source_path.is_dir():
        return index_all_documents()
    if root not in source_path.parents:
        raise ValueError("RAG ingestion is restricted to data/documents.")
    return index_document(str(source_path.relative_to(root)).replace("\\", "/"))


def ingest_documents(path: str) -> dict[str, Any] | list[dict[str, Any]]:
    return ingest_path(path)
