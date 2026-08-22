from __future__ import annotations

from typing import Any, Literal, TypedDict

from langchain_core.messages import BaseMessage


class AgentState(TypedDict, total=False):
    # This is intentionally a normal state value (not add_messages). Each
    # request replaces it with the PostgreSQL summary + two exchanges, so a
    # checkpoint can retain workflow state without expanding future LLM input.
    messages: list[BaseMessage]
    route: Literal["direct", "react"]
    tools_used: list[dict[str, Any]]
    answer: str
    sources: list[Any]
    thread_id: str
