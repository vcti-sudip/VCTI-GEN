from __future__ import annotations

import asyncio
import json
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from app.agents.prompts import DECISION_PROMPT, REACT_SYSTEM_PROMPT
from app.core.logging import logger
from app.schemas.agent import AgentState
from app.services.llms import get_openrouter_llm

# Keep the ReAct loop bounded so a confused tool loop can't blow up latency.
REACT_RECURSION_LIMIT = 6
REACT_TIMEOUT_SECONDS = 300


def _decision_payload(content: str, fallback_query: str) -> dict[str, Any]:
    try:
        payload = json.loads(content)
        rewritten = str(payload.get("rewritten_query") or "").strip()
        return {
            "use_tools": bool(payload.get("use_tools")),
            "answer": str(payload.get("answer", "")),
            "rewritten_query": rewritten or fallback_query,
        }
    except (TypeError, ValueError, json.JSONDecodeError):
        use_tools = "true" in content.lower() or "yes" in content.lower()
        return {
            "use_tools": use_tools,
            "answer": "" if use_tools else content.strip(),
            "rewritten_query": fallback_query,
        }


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

                sources.append(
                    {
                        "source": metadata.get(
                            "source",
                            metadata.get("filename", "Knowledge base"),
                        ),
                        "page": metadata.get(
                            "page",
                            metadata.get("page_number"),
                        ),
                        "score": result.get("score"),
                        "chunk": result.get("content", "")[:700],
                        "fallback_used": payload.get("fallback_used"),
                        "images": result.get(
                            "images",
                            metadata.get("images", []),
                        ),
                    }
                )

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


def _tool_call_status(tool_call_id: str, tool_messages: list[ToolMessage]) -> dict[str, Any]:
    """Inspect the matching ToolMessage to report retry/fallback outcome, for observability."""
    for tm in tool_messages:
        if getattr(tm, "tool_call_id", None) != tool_call_id:
            continue
        try:
            payload = json.loads(tm.content)
        except (TypeError, ValueError, json.JSONDecodeError):
            return {"status": "success"}
        if isinstance(payload, dict) and payload.get("error"):
            return {"status": "error", "detail": payload["error"]}
        if isinstance(payload, dict) and payload.get("fallback_used"):
            return {"status": "success", "fallback_used": payload["fallback_used"]}
        return {"status": "success"}
    return {"status": "unknown"}


def decision_node(state: AgentState) -> dict[str, Any]:
    """Rewrite the query into a self-contained form and decide whether it needs tools.

    Both steps happen in ONE LLM call, not two - so query rewriting adds zero
    extra round trips on the (common) direct-answer path.
    """
    messages = state.get("messages", [])
    query = messages[-1].content if messages else ""
    prompt = (
        DECISION_PROMPT.replace("{conversation_context}", _conversation_context(messages))
        .replace("{query}", str(query))
    )
    response = get_openrouter_llm().invoke([SystemMessage(content=prompt)])
    decision = _decision_payload(response.content, fallback_query=str(query))
    logger.info(
        "Tool decision: use_tools=%s rewritten_query=%r",
        decision["use_tools"],
        decision["rewritten_query"],
    )
    return {
        "route": "react" if decision["use_tools"] else "direct",
        "answer": decision["answer"],
        "rewritten_query": decision["rewritten_query"],
        "messages": messages + ([AIMessage(content=decision["answer"])] if decision["answer"] else []),
        "tools_used": [],
    }


async def react_node(state: AgentState, tools: list[Any], react_agent: Any | None = None) -> dict[str, Any]:
    """Run the second-stage LangGraph ReAct agent with all MCP tools.

    Uses the rewritten query (from decision_node) for the actual tool-facing
    turn, while the persisted `messages` history keeps the user's original
    wording untouched. Bounded by a recursion limit and an overall timeout so
    a stuck tool loop can't blow up response latency.
    """
    messages = state.get("messages", [])

    if not tools:
        msg = "No MCP tools are currently available. Start the MCP servers and try again."
        return {"messages": messages + [AIMessage(content=msg)], "answer": msg, "tools_used": []}

    if react_agent is None:
        msg = "The OpenRouter tool agent is unavailable."
        return {"messages": messages + [AIMessage(content=msg)], "answer": msg, "tools_used": []}

    rewritten_query = state.get("rewritten_query")
    agent_input_messages = messages
    if rewritten_query and messages and isinstance(messages[-1], HumanMessage):
        agent_input_messages = messages[:-1] + [HumanMessage(content=rewritten_query)]

    try:
        result = await asyncio.wait_for(
            react_agent.ainvoke(
                {"messages": agent_input_messages},
                config={"recursion_limit": REACT_RECURSION_LIMIT},
            ),
            timeout=REACT_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError:
        logger.error("react_agent timed out after %ss", REACT_TIMEOUT_SECONDS)
        msg = "That's taking too long to look up right now - could you try again in a moment?"
        return {"messages": messages + [AIMessage(content=msg)], "answer": msg, "tools_used": []}

    result_messages = result.get("messages", []) if isinstance(result, dict) else result
    # Only the NEW messages produced this turn - keeps tools_used/sources scoped
    # to this turn instead of re-collecting everything from prior turns too.
    new_tail = result_messages[len(agent_input_messages):] or result_messages[-1:]
    new_messages = messages + new_tail

    tool_messages = [m for m in new_tail if isinstance(m, ToolMessage)]
    tools_used = [
        {
            "name": call["name"],
            "args": call.get("args", {}),
            **_tool_call_status(call.get("id", ""), tool_messages),
        }
        for message in new_tail
        if isinstance(message, AIMessage)
        for call in (message.tool_calls or [])
    ]

    answer = new_tail[-1].content if new_tail else "The agent did not return a response."
    return {
        "messages": new_messages,
        "answer": answer,
        "tools_used": tools_used,
        "sources": _rag_sources(new_tail),
    }
