"""PDF image extraction with optional PaddleOCR enrichment."""
from __future__ import annotations

from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from app.core.config import settings
from app.core.logging import logger


def image_root() -> Path:
    root = Path(settings.documents_path).resolve().parent / "document_images"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _ocr_text(image_path: Path) -> str:
    """Best-effort OCR; indexing must not fail when OCR is unavailable."""
    try:
        from paddleocr import PaddleOCR

        engine = PaddleOCR(lang="en")
        result = engine.predict(str(image_path)) if hasattr(engine, "predict") else engine.ocr(str(image_path), cls=True)
        lines: list[str] = []
        for page in result or []:
            if isinstance(page, dict):
                lines.extend(str(item) for item in page.get("rec_texts", []) if item)
            elif isinstance(page, list):
                lines.extend(str(item[1][0]) for item in page if len(item) > 1 and item[1])
        return "\n".join(lines)
    except ImportError:
        logger.info("PaddleOCR is not installed; storing PDF images without OCR text.")
    except Exception as exc:
        logger.warning("PaddleOCR failed for %s: %s", image_path.name, exc)
    return ""


def extract_pdf_images(pdf_path: Path, document_id: str) -> list[dict]:
    """Persist embedded PDF images and return page-linked metadata for RAG."""
    try:
        import fitz
    except ImportError:
        logger.warning("PyMuPDF is not installed; skipping PDF image extraction.")
        return []

    target = image_root() / document_id
    target.mkdir(parents=True, exist_ok=True)
    images: list[dict] = []
    document = fitz.open(pdf_path)
    try:
        for page_index, page in enumerate(document):
            for image_index, image in enumerate(page.get_images(full=True)):
                xref = image[0]
                extracted = document.extract_image(xref)
                data = extracted.get("image")
                if not data:
                    continue
                extension = extracted.get("ext", "png")
                image_id = str(uuid5(NAMESPACE_URL, f"{document_id}:{page_index}:{xref}"))
                output = target / f"page-{page_index + 1}-{image_index + 1}.{extension}"
                output.write_bytes(data)
                pix = fitz.Pixmap(document, xref)
                images.append(
                    {
                        "id": image_id,
                        "page_number": page_index + 1,
                        "image_path": str(output.relative_to(image_root())).replace("\\", "/"),
                        "ocr_text": _ocr_text(output),
                        "width": pix.width,
                        "height": pix.height,
                    }
                )
    finally:
        document.close()
    return images
