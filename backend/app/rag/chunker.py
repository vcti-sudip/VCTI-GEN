from app.core.config import settings
from app.core.logging import logger
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document



_text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.rag_chunk_size,
    chunk_overlap=settings.rag_chunk_overlap,
)

def chunk_documents(documents):
    chunked_docs = []
    for document in documents:
        chunks = _text_splitter.split_text(document.page_content)
        for i, chunk in enumerate(chunks):
            chunked_docs.append(Document(
                page_content=chunk,
                metadata={
                    **document.metadata,
                    "chunk": i + 1,
                    "total_chunks": len(chunks),
                }
            ))
    logger.info("Chunked %s documents into %s chunks", len(documents), len(chunked_docs))
    return chunked_docs