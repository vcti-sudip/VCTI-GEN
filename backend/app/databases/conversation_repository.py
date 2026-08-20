from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from app.databases.connection import get_connection


def create_conversation(user_id: str, title: str = "New chat") -> dict[str, Any]:
    conversation_id = str(uuid4())
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("INSERT INTO conversations (id, user_id, title) VALUES (%s, %s, %s)", (conversation_id, user_id, title))
        conn.commit()
    return get_conversation(conversation_id, user_id) or {}


def list_conversations(user_id: str, search: str | None = None) -> list[dict[str, Any]]:
    params: list[Any] = [user_id]
    where = "WHERE user_id = %s"
    if search:
        where += " AND title ILIKE %s"
        params.append(f"%{search}%")
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(f"SELECT id, title, created_at, updated_at FROM conversations {where} ORDER BY updated_at DESC", params)
        return [dict(zip(("id", "title", "created_at", "updated_at"), row)) for row in cursor.fetchall()]


def get_conversation(conversation_id: str, user_id: str) -> dict[str, Any] | None:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT id, title, created_at, updated_at, summary FROM conversations WHERE id = %s AND user_id = %s", (conversation_id, user_id))
        row = cursor.fetchone()
        return dict(zip(("id", "title", "created_at", "updated_at", "summary"), row)) if row else None


def rename_conversation(conversation_id: str, user_id: str, title: str) -> dict[str, Any] | None:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("UPDATE conversations SET title = %s, updated_at = NOW() WHERE id = %s AND user_id = %s", (title.strip()[:120], conversation_id, user_id))
        conn.commit()
    return get_conversation(conversation_id, user_id)


def delete_conversation(conversation_id: str, user_id: str) -> bool:
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("DELETE FROM conversations WHERE id = %s AND user_id = %s", (conversation_id, user_id))
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted


def get_messages(conversation_id: str, user_id: str, limit: int | None = None) -> list[dict[str, Any]]:
    if not get_conversation(conversation_id, user_id):
        return []
    suffix = ""
    params: list[Any] = [conversation_id]
    if limit:
        suffix = " LIMIT %s"
        params.append(limit)
    with get_connection() as conn, conn.cursor() as cursor:
        order = "DESC" if limit else "ASC"
        cursor.execute(f"SELECT id, role, content, metadata, created_at FROM messages WHERE conversation_id = %s ORDER BY created_at {order}{suffix if limit else ''}", params)
        rows = cursor.fetchall()
        if limit:
            rows.reverse()
        return [dict(zip(("id", "role", "content", "metadata", "created_at"), row)) for row in rows]


def add_message(conversation_id: str, role: str, content: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    message_id = str(uuid4())
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("INSERT INTO messages (id, conversation_id, role, content, metadata) VALUES (%s, %s, %s, %s, %s::jsonb)", (message_id, conversation_id, role, content, json.dumps(metadata or {})))
        cursor.execute("UPDATE conversations SET updated_at = NOW() WHERE id = %s", (conversation_id,))
        conn.commit()
    return {"id": message_id, "role": role, "content": content, "metadata": metadata or {}}


def get_memory_context(conversation_id: str, user_id: str) -> tuple[str, list[dict[str, str]]]:
    """Return only this conversation's summary and two latest complete exchanges."""
    conversation = get_conversation(conversation_id, user_id)
    if not conversation:
        return "", []
    messages = get_messages(conversation_id, user_id, limit=4)
    return conversation.get("summary", ""), [
        {"role": item["role"], "content": item["content"]}
        for item in messages
        if item["role"] in {"user", "assistant"}
    ]


def update_conversation_summary(conversation_id: str, user_id: str, user_query: str, assistant_answer: str) -> str:
    """Maintain a compact deterministic summary without adding an extra LLM call."""
    conversation = get_conversation(conversation_id, user_id)
    if not conversation:
        return ""
    previous = (conversation.get("summary") or "").strip()
    exchange = f"User asked: {user_query.strip()[:280]} Assistant answered: {assistant_answer.strip()[:420]}"
    summary = f"{previous} {exchange}".strip()
    # Keep enough continuity for follow-ups while keeping the context inexpensive.
    summary = summary[-1800:]
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("UPDATE conversations SET summary = %s, updated_at = NOW() WHERE id = %s AND user_id = %s", (summary, conversation_id, user_id))
        conn.commit()
    return summary


def add_tool_executions(conversation_id: str, message_id: str, tools: list[dict[str, Any]]) -> None:
    if not tools:
        return
    with get_connection() as conn, conn.cursor() as cursor:
        for tool in tools:
            cursor.execute("INSERT INTO tool_executions (id, conversation_id, message_id, tool_name, arguments, status) VALUES (%s, %s, %s, %s, %s::jsonb, %s)", (str(uuid4()), conversation_id, message_id, tool.get("name", "tool"), json.dumps(tool.get("args", {})), tool.get("status", "success")))
        conn.commit()
