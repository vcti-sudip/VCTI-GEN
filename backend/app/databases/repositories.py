from __future__ import annotations

from app.databases.connection import get_connection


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
