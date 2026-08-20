from __future__ import annotations

from uuid import NAMESPACE_URL, uuid5
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
from qdrant_client.http.models import Filter, FieldCondition, MatchValue
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document

from app.core.config import settings
from app.rag.embeddings import get_embedding

def _client() -> QdrantClient:
    return QdrantClient(path=settings.qdrant_path)


def _ensure_collection(client: QdrantClient) -> None:
    collections = {item.name for item in client.get_collections().collections}
    if settings.qdrant_collection_name not in collections:
        client.create_collection(
            collection_name=settings.qdrant_collection_name,
            vectors_config=VectorParams(size=settings.embedding_dimension, distance=Distance.COSINE),
        )


def build_vectorstore() -> QdrantVectorStore:
    client = _client()
    _ensure_collection(client)
    return QdrantVectorStore(client=client, collection_name=settings.qdrant_collection_name, embedding=get_embedding())

def load_vectorstore() -> QdrantVectorStore:
    return build_vectorstore()

def build_or_load_vectorstore() -> QdrantVectorStore:
    return build_vectorstore()

def add_documents(documents: list[dict[str, Any]]) -> int:
    if not documents:
        return 0
    store = build_vectorstore()
    langchain_documents = []
    point_ids = []
    for item in documents:
        metadata = {**item.get("metadata", {}), "document_id": item["id"]}
        langchain_documents.append(Document(page_content=item["content"], metadata=metadata))
        point_ids.append(str(uuid5(NAMESPACE_URL, item["id"])))
    store.add_documents(langchain_documents, ids=point_ids)
    return len(documents)


def delete_document_vectors(document_id: str) -> None:
    _client().delete(
        collection_name=settings.qdrant_collection_name,
        points_selector=Filter(
            must=[FieldCondition(key="metadata.document_id", match=MatchValue(value=document_id))]
        ),
        wait=True,
    )
def similarity_search(query: str, limit: int = 3) -> list[dict[str, Any]]:
    results = build_vectorstore().similarity_search_with_score(query, k=limit)
    return [
        {
            "id": item.metadata.get("document_id", item.metadata.get("source", "unknown")),
            "content": item.page_content,
            "metadata": item.metadata,
            "score": 1.0 / (1.0 + score),
        }
        for item, score in results
    ]

def list_documents(limit: int = 10) -> list[dict[str, Any]]:
    records, _ = _client().scroll(
        collection_name=settings.qdrant_collection_name,
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )
    return [
        {
            "id": str(record.id),
            "content": (record.payload or {}).get("page_content", ""),
            "metadata": (record.payload or {}).get("metadata", {}),
        }
        for record in records
    ]
