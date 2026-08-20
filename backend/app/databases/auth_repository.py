from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.core.security import hash_password
from app.databases.connection import get_connection


def _user(row: tuple[Any, ...] | None) -> dict[str, Any] | None:
    if not row:
        return None
    keys = ("id", "email", "display_name", "password_hash", "role", "can_upload", "created_at")
    return dict(zip(keys, row))


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT id, email, display_name, password_hash, role, can_upload, created_at FROM users WHERE email = %s", (email.lower(),))
        return _user(cursor.fetchone())


def get_user(user_id: str) -> dict[str, Any] | None:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT id, email, display_name, password_hash, role, can_upload, created_at FROM users WHERE id = %s", (user_id,))
        return _user(cursor.fetchone())


def create_user(email: str, password: str, display_name: str | None = None, role: str = "user", can_upload: bool = True) -> dict[str, Any]:
    user_id = str(uuid4())
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            "INSERT INTO users (id, email, display_name, password_hash, role, can_upload) VALUES (%s, %s, %s, %s, %s, %s)",
            (user_id, email.lower(), display_name or email.split("@", 1)[0], hash_password(password), role, can_upload),
        )
        conn.commit()
    return get_user(user_id) or {}


def ensure_admin_user() -> None:
    if not get_user_by_email("sudip@admin.vcti"):
        create_user("sudip@admin.vcti", "admin1234", "Sudip Das", role="admin", can_upload=True)


def list_users() -> list[dict[str, Any]]:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT id, email, display_name, password_hash, role, can_upload, created_at FROM users ORDER BY created_at DESC")
        return [{key: value for key, value in item.items() if key != "password_hash"} for row in cursor.fetchall() if (item := _user(row))]


def dashboard_stats() -> dict[str, int]:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT (SELECT COUNT(*) FROM users), (SELECT COUNT(*) FROM conversations), (SELECT COUNT(*) FROM messages), (SELECT COUNT(*) FROM documents)")
        users, conversations, messages, documents = cursor.fetchone()
        return {"users": users, "conversations": conversations, "messages": messages, "documents": documents}
