from __future__ import annotations

from typing import Any, Literal, TypedDict

from langchain_core.messages import BaseMessage


class AgentState(TypedDict, total=False):
    messages: list[BaseMessage]
    route: Literal["direct", "react"]
    tools_used: list[dict[str, Any]]
    answer: str
    sources: list[Any]
    thread_id: str
