from __future__ import annotations

from typing import Any

from app.databases.connection import get_connection


def _ensure_documents_table(cursor) -> None:
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            document_id TEXT PRIMARY KEY,
            filename TEXT NOT NULL UNIQUE,
            file_hash TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )


def get_document_by_filename(filename: str) -> dict | None:
    with get_connection() as conn, conn.cursor() as cursor:
        _ensure_documents_table(cursor)
        cursor.execute(
            "SELECT document_id, filename, file_hash, status, created_at, updated_at, content_type, file_size FROM documents WHERE filename = %s",
            (filename,),
        )
        row = cursor.fetchone()
        conn.commit()
    if not row:
        return None
    return dict(zip(("document_id", "filename", "file_hash", "status", "created_at", "updated_at", "content_type", "file_size"), row))


def list_document_metadata() -> list[dict]:
    with get_connection() as conn, conn.cursor() as cursor:
        _ensure_documents_table(cursor)
        cursor.execute("SELECT document_id, filename, file_hash, status, created_at, updated_at, content_type, file_size FROM documents ORDER BY updated_at DESC")
        rows = cursor.fetchall()
        conn.commit()
    keys = ("document_id", "filename", "file_hash", "status", "created_at", "updated_at", "content_type", "file_size")
    return [dict(zip(keys, row)) for row in rows]


def upsert_document_metadata(
    document_id: str,
    filename: str,
    file_hash: str,
    status: str,
    *,
    content_type: str | None = None,
    file_size: int | None = None,
) -> None:
    with get_connection() as conn, conn.cursor() as cursor:
        _ensure_documents_table(cursor)
        cursor.execute(
            """
            INSERT INTO documents (document_id, filename, file_hash, status, content_type, file_size)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (filename) DO UPDATE SET
                document_id = EXCLUDED.document_id,
                file_hash = EXCLUDED.file_hash,
                status = EXCLUDED.status,
                content_type = COALESCE(EXCLUDED.content_type, documents.content_type),
                file_size = COALESCE(EXCLUDED.file_size, documents.file_size),
                updated_at = NOW()
            """,
            (document_id, filename, file_hash, status, content_type, file_size),
        )
        conn.commit()


def delete_document_metadata(document_id: str) -> None:
    with get_connection() as conn, conn.cursor() as cursor:
        _ensure_documents_table(cursor)
        cursor.execute("DELETE FROM documents WHERE document_id = %s", (document_id,))
        conn.commit()


def replace_document_images(document_id: str, images: list[dict[str, Any]]) -> None:
    """Replace OCR/image metadata after a document is re-indexed."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("DELETE FROM document_images WHERE document_id = %s", (document_id,))
        for image in images:
            cursor.execute(
                """
                INSERT INTO document_images (id, document_id, page_number, image_path, ocr_text, width, height)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    image["id"], document_id, image["page_number"], image["image_path"],
                    image.get("ocr_text", ""), image.get("width"), image.get("height"),
                ),
            )
        conn.commit()


def get_document_images(document_id: str) -> list[dict[str, Any]]:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            "SELECT id, page_number, image_path, ocr_text, width, height FROM document_images WHERE document_id = %s ORDER BY page_number, id",
            (document_id,),
        )
        rows = cursor.fetchall()
    keys = ("id", "page_number", "image_path", "ocr_text", "width", "height")
    return [dict(zip(keys, row)) for row in rows]


def get_document_image(image_id: str) -> dict[str, Any] | None:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            "SELECT id, document_id, page_number, image_path, ocr_text, width, height FROM document_images WHERE id = %s",
            (image_id,),
        )
        row = cursor.fetchone()
    if not row:
        return None
    return dict(zip(("id", "document_id", "page_number", "image_path", "ocr_text", "width", "height"), row))


def fetch_recent_messages(session_id: str, limit: int = 20) -> list[dict]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT role, content
                FROM chat_messages
                WHERE session_id = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (session_id, limit),
            )
            rows = cursor.fetchall()
            return [{"role": role, "content": content} for role, content in reversed(rows)]
