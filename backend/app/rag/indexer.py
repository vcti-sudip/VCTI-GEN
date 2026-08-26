from __future__ import annotations

import hashlib
import mimetypes
import shutil
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from app.core.config import settings
from app.core.logging import logger
from app.databases.repositories import (
    delete_document_metadata,
    get_document_by_filename,
    list_document_metadata,
    replace_document_images,
    upsert_document_metadata,
)
from app.rag.chunker import chunk_documents
from app.rag.loader import SUPPORTED_EXTENSIONS, load_documents
from app.rag.ocr import extract_pdf_images, image_root
from app.rag.vectorstore import build_vectorstore, delete_document_vectors


def documents_root() -> Path:
    root = Path(settings.documents_path).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def safe_document_path(filename: str) -> Path:
    root = documents_root()
    path = (root / filename).resolve()
    if path != root and root not in path.parents:
        raise ValueError("The document path is outside data/documents.")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Supported files are PDF, DOCX, Markdown, TXT, and HTML.")
    return path


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def document_id_for(filename: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"vcti-doc:{filename}"))


def index_document(filename: str, force: bool = False) -> dict:
    path = safe_document_path(filename)
    if not path.is_file():
        raise FileNotFoundError(filename)

    digest = file_hash(path)
    existing = get_document_by_filename(filename)
    if existing and existing["file_hash"] == digest and existing["status"] == "indexed" and not force:
        return {**existing, "changed": False, "chunks": 0}

    document_id = existing["document_id"] if existing else document_id_for(filename)
    metadata = {
        "content_type": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        "file_size": path.stat().st_size,
    }
    upsert_document_metadata(document_id, filename, digest, "indexing", **metadata)
    try:
        if existing:
            delete_document_vectors(document_id)
            shutil.rmtree(image_root() / document_id, ignore_errors=True)
        images = extract_pdf_images(path, document_id) if path.suffix.lower() == ".pdf" else []
        replace_document_images(document_id, images)
        images_by_page: dict[int, list[dict]] = {}
        for image in images:
            images_by_page.setdefault(image["page_number"], []).append(
                {key: image[key] for key in ("id", "page_number", "ocr_text", "width", "height")}
            )
        documents = load_documents(path, document_id=document_id, source=filename, page_images=images_by_page)
        chunks = chunk_documents(documents)

        # Enrich every chunk with stable document/page/image metadata so that
        # retrieval can return source information and related images.
        for chunk in chunks:
            metadata = dict(chunk.metadata or {})

            # PyPDFLoader commonly provides `page` as a zero-based index.
            # Support `page_number` as well in case the loader already adds it.
            raw_page = metadata.get("page_number")
            if raw_page is None:
                raw_page = metadata.get("page")

            try:
                page_number = int(raw_page) + 1 if metadata.get("page") is not None and metadata.get("page_number") is None else int(raw_page)
            except (TypeError, ValueError):
                page_number = None

            page_images = images_by_page.get(page_number or -1, [])

            metadata.update(
                {
                    "document_id": document_id,
                    "filename": filename,
                    "source": filename,
                    "page_number": page_number,
                    "page_label": (
                        metadata.get("page_label")
                        or (f"Page {page_number}" if page_number is not None else None)
                    ),
                    "images": page_images,
                }
            )

            # Remove None values to keep vector-store metadata clean.
            chunk.metadata = {
                key: value
                for key, value in metadata.items()
                if value is not None
            }

        ids = [
            str(uuid5(NAMESPACE_URL, f"{document_id}:{index}"))
            for index, _ in enumerate(chunks)
        ]
        if chunks:
            build_vectorstore().add_documents(chunks, ids=ids)
        upsert_document_metadata(document_id, filename, digest, "indexed", **metadata)
        logger.info("Indexed document filename=%s chunks=%s", filename, len(chunks))
        return {
            "document_id": document_id,
            "filename": filename,
            "file_hash": digest,
            "status": "indexed",
            "changed": True,
            "chunks": len(chunks),
            "file_size": metadata["file_size"],
            "content_type": metadata["content_type"],
            "image_count": len(images),
        }
    except Exception:
        upsert_document_metadata(document_id, filename, digest, "failed", **metadata)
        logger.exception("Document indexing failed filename=%s", filename)
        raise


def delete_document(filename: str) -> dict:
    existing = get_document_by_filename(filename)
    path = safe_document_path(filename)
    existed = bool(existing or path.exists())
    if existing:
        delete_document_vectors(existing["document_id"])
        delete_document_metadata(existing["document_id"])
        shutil.rmtree(image_root() / existing["document_id"], ignore_errors=True)
    if path.exists():
        path.unlink()
    return {"filename": filename, "deleted": existed}


def list_documents() -> list[dict]:
    return list_document_metadata()


def index_all_documents() -> list[dict]:
    root = documents_root()
    current_files = {
        str(path.relative_to(root)).replace("\\", "/")
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    }
    results = [index_document(filename) for filename in sorted(current_files)]
    for metadata in list_document_metadata():
        if metadata["filename"] not in current_files:
            delete_document(metadata["filename"])
            results.append({"filename": metadata["filename"], "deleted": True})
    return results
