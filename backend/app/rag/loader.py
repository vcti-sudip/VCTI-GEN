from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from core.logging import logger

def _add_text_metadata(documents, document_id, source):
    for document in documents:
        document.metadata.update({
            "document_id": document_id,
            "page": document.metadata.get("page", 0) + 1,
            "source": source,
            "element_type": "text",
        })
    return documents


def load_documents(path, document_id=None, source=None):
    """Load one PDF with multimodal enrichment, or all PDFs in a directory."""
    path = Path(path)
    if path.is_file() and path.suffix.lower() == ".pdf":
        document_id = document_id or path.stem
        source = source or path.name
        loader = PyPDFLoader(str(path))
    elif path.is_dir():
        loader = DirectoryLoader(str(path), glob="**/*.pdf", loader_cls=PyPDFLoader)
    else:
        raise ValueError("Provide a PDF file or a directory containing PDFs.")

    docs = loader.load()
    if path.is_file():
        docs = _add_text_metadata(docs, document_id, source)
    logger.info("Loaded %s text pages from %s", len(docs), path)
    return docs
