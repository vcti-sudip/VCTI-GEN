from __future__ import annotations

from .vectorstore import build_vectorstore

def similarity_search(query: str, limit: int = 3) -> list[dict[str, str]]:
    """Perform a similarity search on the indexed documents."""
    vectorstore = build_vectorstore()
    results = vectorstore.similarity_search_with_score(query, k=limit)
    return [
        {
            "content": result[0].page_content,
            "metadata": result[0].metadata,
            "score": result[1],
        }
        for result in results
    ]