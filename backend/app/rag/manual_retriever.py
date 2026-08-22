from typing import Any

from langchain_core.documents import Document

from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever

from app.core.config import settings
from app.core.logging import logger

from app.rag.vectorstore import build_vectorstore, get_client


def similarity_search(query: str, limit: int = 3) -> list[dict[str, Any]]:

    results = build_vectorstore().similarity_search_with_score(
        query,
        k=limit,
    )
    return [
        {
            "id": doc.metadata.get(
                "document_id",
                doc.metadata.get("source", "unknown"),
            ),
            "content": doc.page_content,
            "metadata": doc.metadata,
            "score": 1 / (1 + score), # 
        }
        for doc, score in results
    ]


def list_documents(limit: int = 1000):

    records, _ = get_client().scroll(
        collection_name=settings.qdrant_collection_name,
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )

    docs = []

    for record in records:

        payload = record.payload or {}

        docs.append(
            Document(
                page_content=payload.get("page_content", ""),
                metadata=payload.get("metadata", {}),
            )
        )

    return docs


def build_hybrid_retriever():

    logger.info("Loading documents from Qdrant")

    docs = list_documents()

    if not docs:
        raise ValueError(
            "No documents found in Qdrant collection"
        )

    vectorstore = build_vectorstore()

    # Dense Retriever
    dense_retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": settings.rag_top_k
        },
    )

    # Sparse Retriever
    bm25_retriever = BM25Retriever.from_documents(
        docs
    )

    bm25_retriever.k = settings.rag_top_k

    # Hybrid Fusion
    retriever = EnsembleRetriever(
        retrievers=[
            bm25_retriever,
            dense_retriever,
        ],
        weights=[
            0.4,
            0.6,
        ],
    )

    logger.info(
        f"Hybrid retriever ready "
        f"(BM25 + Qdrant)"
    )

    return retriever