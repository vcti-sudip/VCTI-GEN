from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)
    status: Literal["success", "failed"] = "success"


class AgentState(BaseModel):
    messages: list[Any] = Field(default_factory=list)
    tools_used: list[ToolCall] = Field(default_factory=list)
    answer: str = ""
    sources: list[str] = Field(default_factory=list)
    thread_id: str = "thread-001"
