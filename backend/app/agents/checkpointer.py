"""LangGraph checkpoint lifecycle backed by the application's PostgreSQL DB."""
from __future__ import annotations

from typing import Any

from app.core.config import settings


_connection: Any | None = None
_checkpointer: Any | None = None


async def get_checkpointer() -> Any:
    """Return the singleton async PostgresSaver and create its tables once."""
    global _connection, _checkpointer
    if _checkpointer is not None:
        return _checkpointer

    import psycopg
    from psycopg.rows import dict_row
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

    _connection = await psycopg.AsyncConnection.connect(
        settings.database_url,
        autocommit=True,
        prepare_threshold=0,
        row_factory=dict_row,
    )
    _checkpointer = AsyncPostgresSaver(_connection)
    await _checkpointer.setup()
    return _checkpointer


async def setup_checkpointer() -> None:
    """Initialize checkpoint tables during FastAPI startup."""
    await get_checkpointer()


async def close_checkpointer() -> None:
    """Release the Psycopg connection during FastAPI shutdown."""
    global _connection, _checkpointer
    if _connection is not None:
        await _connection.close()
    _connection = None
    _checkpointer = None
