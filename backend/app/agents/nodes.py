from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from app.agents.prompts import DECISION_PROMPT, REACT_SYSTEM_PROMPT
from app.core.logging import logger
from app.schemas.agent import AgentState
from app.services.llms import get_ollama_llm


def _decision_payload(content: str) -> dict[str, Any]:
    try:
        payload = json.loads(content)
        return {"use_tools": bool(payload.get("use_tools")), "answer": str(payload.get("answer", ""))}
    except (TypeError, ValueError, json.JSONDecodeError):
        use_tools = "true" in content.lower() or "yes" in content.lower()
        return {"use_tools": use_tools, "answer": "" if use_tools else content.strip()}


def _rag_sources(messages: list[Any]) -> list[dict[str, Any]]:
    """Extract compact, UI-safe citation details from the RAG MCP tool response."""
    sources: list[dict[str, Any]] = []
    for message in messages:
        if not isinstance(message, ToolMessage):
            continue
        try:
            payload = json.loads(message.content)
            for result in payload.get("results", []):
                metadata = result.get("metadata", {})
                sources.append({
                    "source": metadata.get("source", metadata.get("filename", "Knowledge base")),
                    "page": metadata.get("page", metadata.get("page_number")),
                    "score": result.get("score"),
                    "chunk": result.get("content", "")[:700],
                })
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
    return sources


def _conversation_context(messages: list[Any]) -> str:
    """Render bounded graph state for the router without losing follow-ups."""
    context: list[str] = []
    for message in messages[:-1]:
        content = str(getattr(message, "content", "")).strip()
        if not content:
            continue
        if isinstance(message, SystemMessage):
            context.append(f"Memory: {content}")
        elif isinstance(message, HumanMessage):
            context.append(f"User: {content}")
        elif isinstance(message, AIMessage):
            context.append(f"Assistant: {content}")
    return "\n".join(context) if context else "No prior conversation context."


def decision_node(state: AgentState) -> dict[str, Any]:
    """Decide whether the request should go to the MCP ReAct agent."""
    messages = state.get("messages", [])
    query = messages[-1].content if messages else ""
    prompt = (
        DECISION_PROMPT.replace("{conversation_context}", _conversation_context(messages))
        .replace("{query}", str(query))
    )
    response = get_ollama_llm().invoke([SystemMessage(content=prompt)])
    decision = _decision_payload(response.content)
    logger.info("Tool decision: use_tools=%s", decision["use_tools"])
    return {
        "route": "react" if decision["use_tools"] else "direct",
        "answer": decision["answer"],
        "messages": messages + ([AIMessage(content=decision["answer"])] if decision["answer"] else []),
        "tools_used": [],
    }


async def react_node(state: AgentState, tools: list[Any], react_agent: Any | None = None) -> dict[str, Any]:
    """Run the second-stage LangGraph ReAct agent with all MCP tools."""
    if not tools:
        return {
            "messages": state.get("messages", []) + [AIMessage(content="No MCP tools are currently available. Start the MCP servers and try again.")],
            "answer": "No MCP tools are currently available. Start the MCP servers and try again.",
            "tools_used": [],
        }

    if react_agent is None:
        return {
            "messages": state.get("messages", []) + [AIMessage(content="The Ollama tool agent is unavailable.")],
            "answer": "The Ollama tool agent is unavailable.",
            "tools_used": [],
        }

    result = await react_agent.ainvoke(
        {
            "messages": state["messages"]
        }
    )
    messages = result.get("messages", []) if isinstance(result, dict) else result

    answer = messages[-1].content if messages else "The agent did not return a response."
    tools_used = [
        {"name": call["name"], "args": call.get("args", {}), "status": "success"}
        for message in messages
        if isinstance(message, AIMessage)
        for call in message.tool_calls or []
    ]
    return {"messages": messages, "answer": answer, "tools_used": tools_used, "sources": _rag_sources(messages)}
