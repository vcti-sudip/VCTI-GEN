from __future__ import annotations

import os
from typing import Any

import chromadb

from app.core.config import settings


ensure_storage = lambda: os.makedirs(settings.chroma_persist_directory, exist_ok=True)

ensure_storage()

_client = chromadb.PersistentClient(path=settings.chroma_persist_directory)
_collection = _client.get_or_create_collection(name=settings.chroma_collection_name)


def add_documents(documents: list[dict[str, Any]]) -> int:
    if not documents:
        return 0

    ids = [item["id"] for item in documents]
    contents = [item["content"] for item in documents]
    metadatas = [item.get("metadata", {}) for item in documents]
    _collection.add(documents=contents, ids=ids, metadatas=metadatas)
    return len(documents)


def list_documents(limit: int = 10) -> list[dict[str, Any]]:
    results = _collection.get(limit=limit)
    items = []
    for idx, doc_id in enumerate(results.get("ids", [])):
        items.append({
            "id": doc_id,
            "content": results.get("documents", [])[idx],
            "metadata": results.get("metadatas", [])[idx],
        })
    return items


def similarity_search(query: str, limit: int = 3) -> list[dict[str, Any]]:
    results = _collection.query(query_texts=[query], n_results=limit)
    items = []
    for idx, doc_id in enumerate(results.get("ids", [[]])[0]):
        items.append({
            "id": doc_id,
            "content": results.get("documents", [[]])[0][idx],
            "metadata": results.get("metadatas", [[]])[0][idx],
            "distance": results.get("distances", [[]])[0][idx] if results.get("distances") else None,
        })
    return items

