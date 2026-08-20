from __future__ import annotations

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
            "SELECT document_id, filename, file_hash, status, created_at, updated_at FROM documents WHERE filename = %s",
            (filename,),
        )
        row = cursor.fetchone()
        conn.commit()
    if not row:
        return None
    return dict(zip(("document_id", "filename", "file_hash", "status", "created_at", "updated_at"), row))


def list_document_metadata() -> list[dict]:
    with get_connection() as conn, conn.cursor() as cursor:
        _ensure_documents_table(cursor)
        cursor.execute("SELECT document_id, filename, file_hash, status, created_at, updated_at FROM documents ORDER BY filename")
        rows = cursor.fetchall()
        conn.commit()
    keys = ("document_id", "filename", "file_hash", "status", "created_at", "updated_at")
    return [dict(zip(keys, row)) for row in rows]


def upsert_document_metadata(document_id: str, filename: str, file_hash: str, status: str) -> None:
    with get_connection() as conn, conn.cursor() as cursor:
        _ensure_documents_table(cursor)
        cursor.execute(
            """
            INSERT INTO documents (document_id, filename, file_hash, status)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (filename) DO UPDATE SET
                document_id = EXCLUDED.document_id,
                file_hash = EXCLUDED.file_hash,
                status = EXCLUDED.status,
                updated_at = NOW()
            """,
            (document_id, filename, file_hash, status),
        )
        conn.commit()


def delete_document_metadata(document_id: str) -> None:
    with get_connection() as conn, conn.cursor() as cursor:
        _ensure_documents_table(cursor)
        cursor.execute("DELETE FROM documents WHERE document_id = %s", (document_id,))
        conn.commit()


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
