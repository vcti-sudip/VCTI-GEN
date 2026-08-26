from __future__ import annotations

from .vectorstore import build_vectorstore


def similarity_search(query: str, limit: int = 3) -> list[dict]:
    """Perform a similarity search and return source/image metadata."""

    vectorstore = build_vectorstore()
    results = vectorstore.similarity_search_with_score(query, k=limit)

    output: list[dict] = []

    for document, score in results:
        metadata = dict(document.metadata or {})

        filename = (
            metadata.get("filename")
            or metadata.get("source")
            or metadata.get("file_name")
        )

        # PyPDFLoader normally stores `page` as zero-based.
        page_number = metadata.get("page_number")

        if page_number is None and metadata.get("page") is not None:
            try:
                page_number = int(metadata["page"]) + 1
            except (TypeError, ValueError):
                page_number = metadata.get("page")

        page_label = metadata.get("page_label")

        if not page_label and page_number is not None:
            page_label = f"Page {page_number}"

        raw_images = metadata.get("images") or []

        images = []

        for image in raw_images:
            image_id = image.get("id")

            if not image_id:
                continue

            images.append(
                {
                    "id": image_id,
                    "url": f"/rag/images/{image_id}",
                    "page_number": image.get(
                        "page_number",
                        page_number,
                    ),
                    "width": image.get("width"),
                    "height": image.get("height"),
                    "ocr_text": image.get("ocr_text", ""),
                    "image_path": image.get("image_path"),
                }
            )

        output.append(
            {
                "content": document.page_content,
                "metadata": {
                    **metadata,
                    "document_id": metadata.get("document_id"),
                    "filename": filename,
                    "source": filename,
                    "page_number": page_number,
                    "page_label": page_label,
                },
                "images": images,
                "score": score,
            }
        )

    return output