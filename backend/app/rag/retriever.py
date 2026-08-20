from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever

from app.core.config import settings
from app.core.logging import logger


def build_retriever(pages, vectorstore):
    """Build a simple hybrid lexical and dense retriever."""
    bm25_retriever = BM25Retriever.from_documents(pages, k=settings.rag_top_k)
    dense_retriever = vectorstore.as_retriever(search_type="similarity", search_kwargs={"k": settings.rag_top_k})
    retriever = EnsembleRetriever(retrievers=[bm25_retriever, dense_retriever], weights=[0.5, 0.5])
    logger.info("Hybrid retriever built")
    return retriever
