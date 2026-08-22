from __future__ import annotations

from uuid import NAMESPACE_URL, uuid5
from typing import Any

from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient, models
from qdrant_client.http.models import Distance, SparseVectorParams, VectorParams, Filter, FieldCondition, MatchValue

from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document

from app.core.config import settings
from app.services.embeddings import get_embedding


def get_client() -> QdrantClient:
    return QdrantClient(path=settings.qdrant_path)

sparse_embeddings = FastEmbedSparse(model_name="Qdrant/bm25")


def _ensure_collection(client: QdrantClient) -> None:
    collections = {c.name for c in client.get_collections().collections}

    if settings.qdrant_collection_name not in collections:
        client.create_collection(
            collection_name=settings.qdrant_collection_name,
            vectors_config=VectorParams(
                size=settings.embedding_dimension,
                distance=Distance.COSINE,
            ),
            sparse_vectors_config={
                "sparse": SparseVectorParams(index=models.SparseIndexParams(on_disk=False))
    }
        )


def build_vectorstore() -> QdrantVectorStore:
    client = get_client()
    _ensure_collection(client)

    return QdrantVectorStore(
        client=client,
        collection_name=settings.qdrant_collection_name,
        embedding=get_embedding(),
        sparse_embedding=sparse_embeddings,
        retrieval_mode=RetrievalMode.HYBRID,
        vector_name="dense",
        sparse_vector_name="sparse",
    )


def load_vectorstore() -> QdrantVectorStore:
    return build_vectorstore()


def build_or_load_vectorstore() -> QdrantVectorStore:
    return build_vectorstore()


def add_documents(documents: list[dict[str, Any]]) -> int:
    if not documents:
        return 0
    store = build_vectorstore()
    docs = []
    ids = []
    for item in documents:
        metadata = {
            **item.get("metadata", {}),
            "document_id": item["id"],
        }
        docs.append(
            Document(
                page_content=item["content"],
                metadata=metadata,
            )
        )
        ids.append(str(uuid5(NAMESPACE_URL, item["id"])))
    store.add_documents(docs, ids=ids)

    return len(docs)


def delete_document_vectors(document_id: str) -> None:

    get_client().delete(
        collection_name=settings.qdrant_collection_name,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="metadata.document_id",
                    match=MatchValue(value=document_id),
                )
            ]
        ),
        wait=True,
    )
    
