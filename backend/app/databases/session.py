from __future__ import annotations

from datetime import datetime
from typing import Any

from app.databases.connection import get_connection


def save_session(session_id: str, summary: str | None = None, metadata: dict[str, Any] | None = None) -> None:
    metadata = metadata or {}
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO chat_sessions (id, summary, metadata, updated_at)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET summary = EXCLUDED.summary, metadata = EXCLUDED.metadata, updated_at = EXCLUDED.updated_at
                """,
                (session_id, summary, metadata, datetime.utcnow()),
            )
            conn.commit()


def load_session(session_id: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, summary, metadata, created_at FROM chat_sessions WHERE id = %s",
                (session_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "id": row[0],
                "summary": row[1],
                "metadata": row[2] or {},
                "created_at": row[3],
            }


def save_message(session_id: str, role: str, content: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO chat_messages (session_id, role, content) VALUES (%s, %s, %s)",
                (session_id, role, content),
            )
            conn.commit()
