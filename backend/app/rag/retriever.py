from core.config import settings
from core.logging import logger

from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever

def build_retriever(pages, vectorstore):
    # Initialize the BM25 retriever
    bm25_retriever = BM25Retriever.from_documents(
        documents=pages,
        k=settings.BM25_TOP_K
    )
    
    # Initialize the Dense retriever (using Qdrant vectorstore)
    dense_retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.DENSE_TOP_K}
    )
    
    # Combine both retrievers using EnsembleRetriever with RRF
    hybrid_retriever = EnsembleRetriever(
        retrievers=[bm25_retriever, dense_retriever],
        weights=[0.5, 0.5],  
        fusion_method="rrf" 
    )
    
    logger.info("[Hybrid Retriever] built successfully.")
    return hybrid_retriever
