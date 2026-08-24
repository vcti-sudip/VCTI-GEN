from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

from app.core.logging import logger


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".md", ".markdown", ".txt", ".html", ".htm"}


def _metadata(document_id: str, source: str, page: int = 1, images: list[dict] | None = None) -> dict:
    return {
        "document_id": document_id,
        "source": source,
        "page": page,
        "element_type": "text",
        "images": images or [],
    }


def load_documents(
    path: str | Path,
    document_id: str | None = None,
    source: str | None = None,
    page_images: dict[int, list[dict]] | None = None,
) -> list[Document]:
    """Load one supported file or every supported file below a directory."""
    path = Path(path)
    if path.is_dir():
        documents: list[Document] = []
        for file_path in sorted(path.rglob("*")):
            if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                documents.extend(load_documents(file_path))
        return documents

    if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported document path: {path}")

    document_id = document_id or path.stem
    source = source or path.name
    extension = path.suffix.lower()

    if extension == ".pdf":
        loaded = PyPDFLoader(str(path)).load()
        documents = [
            Document(
                page_content=item.page_content,
                metadata=_metadata(document_id, source, index + 1, (page_images or {}).get(index + 1)),
            )
            for index, item in enumerate(loaded)
        ]
    elif extension == ".docx":
        from docx import Document as DocxDocument

        docx = DocxDocument(str(path))
        text = "\n".join(paragraph.text for paragraph in docx.paragraphs if paragraph.text.strip())
        documents = [Document(page_content=text, metadata=_metadata(document_id, source))]
    else:
        raw = path.read_text(encoding="utf-8", errors="ignore")
        text = BeautifulSoup(raw, "html.parser").get_text("\n", strip=True) if extension in {".html", ".htm"} else raw
        documents = [Document(page_content=text, metadata=_metadata(document_id, source))]

    logger.info("Loaded %s document units from %s", len(documents), path)
    return documents
