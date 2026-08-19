from __future__ import annotations

import re
from typing import Any, Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.core.logging import logger
from app.rag.vectorstore import similarity_search
from app.services.llms import get_llm, has_llm_credentials
from app.services.tool_service import TOOLS, get_weather, rag_query, scrape_url, search_web


class AgentState(dict):
    messages: list
    tools_used: list
    answer: str
    sources: list[str]
    thread_id: str


def _extract_tools_used(messages: list[Any]) -> list[dict]:
    tools_used: list[dict] = []
    for message in messages:
        if isinstance(message, AIMessage):
            for tool_call in getattr(message, "tool_calls", []) or []:
                tools_used.append({
                    "name": tool_call.get("name"),
                    "args": tool_call.get("args", {}),
                    "status": "success",
                })
    return tools_used


def _select_tools_for_query(query: str) -> list[dict]:
    lower = query.lower()
    selected: list[dict] = []

    if "weather" in lower:
        city = "Bangalore" if "bangalore" in lower else re.findall(r"in\s+([A-Za-z ]+)", query)[0].strip() if re.search(r"in\s+[A-Za-z ]+", query) else "Bangalore"
        selected.append({"name": "get_weather", "args": {"city": city}})

    if any(keyword in lower for keyword in ["search", "latest", "release", "langgraph", "web"]):
        selected.append({"name": "search_web", "args": {"query": query}})

    if any(keyword in lower for keyword in ["scrape", "page", "website", "url"]) or "http" in lower:
        match = re.search(r"https?://\S+", query)
        url = match.group(0) if match else "https://example.com"
        selected.append({"name": "scrape_url", "args": {"url": url}})

    if any(keyword in lower for keyword in ["leave", "policy", "document", "documents", "vacation", "knowledge base", "indexed"]):
        selected.append({"name": "rag_query", "args": {"query": query, "top_k": 3}})

    if "list pdf" in lower or "list documents" in lower or "knowledge base" in lower:
        selected.append({"name": "list_rag_documents", "args": {}})

    deduped = []
    seen = set()
    for item in selected:
        key = item["name"]
        if key not in seen:
            seen.add(key)
            deduped.append(item)
    return deduped


def _execute_selected_tools(query: str) -> dict:
    selected = _select_tools_for_query(query)
    if not selected:
        return {
            "answer": "I can answer general questions, look up weather, search the web, scrape a URL, or query the knowledge base.",
            "tools_used": [],
            "sources": [],
        }

    used = []
    outputs = []
    sources = []

    for tool_spec in selected:
        tool_name = tool_spec["name"]
        tool_args = tool_spec["args"]
        tool_fn = next((tool for tool in TOOLS if tool.name == tool_name), None)
        if tool_fn is None:
            continue
        result = tool_fn.invoke(tool_args)
        used.append({"name": tool_name, "args": tool_args, "status": "success"})
        outputs.append(result)
        if tool_name == "scrape_url":
            sources.append(tool_args.get("url"))

    answer = "\n\n".join(str(item) for item in outputs)
    return {
        "answer": answer if answer else "The requested action was completed.",
        "tools_used": used,
        "sources": sources,
    }


def _fallback_answer(query: str) -> dict:
    return _execute_selected_tools(query)


def agent_node(state: dict) -> dict:
    messages = state["messages"]
    query = messages[-1].content if messages else ""
    llm = get_llm()

    if llm is None or not has_llm_credentials():
        fallback = _fallback_answer(query)
        state["answer"] = fallback["answer"]
        state["tools_used"] = fallback["tools_used"]
        state["sources"] = fallback["sources"]
        state["messages"] = list(messages) + [AIMessage(content=fallback["answer"])]
        return state

    bound = llm.bind_tools(TOOLS)
    response = bound.invoke(messages)

    if not getattr(response, "tool_calls", None):
        fallback = _fallback_answer(query)
        if fallback["tools_used"]:
            state["answer"] = fallback["answer"]
            state["tools_used"] = fallback["tools_used"]
            state["sources"] = fallback["sources"]
            state["messages"] = list(messages) + [AIMessage(content=fallback["answer"])]
            return state

    state["messages"] = list(messages) + [response]
    state["answer"] = response.content or ""
    state["tools_used"] = _extract_tools_used(state["messages"])
    state["sources"] = []
    return state


def should_continue(state: dict) -> Literal["tools", END]:
    messages = state["messages"]
    if not messages:
        return END

    last_message = messages[-1]
    if isinstance(last_message, AIMessage) and getattr(last_message, "tool_calls", None):
        return "tools"
    return END


def _finalize_result(state: dict, thread_id: str) -> dict:
    messages = state.get("messages", [])
    final_ai = next((message for message in reversed(messages) if isinstance(message, AIMessage)), None)
    answer = final_ai.content if final_ai is not None else state.get("answer", "")
    tools_used = state.get("tools_used") or _extract_tools_used(messages)
    sources = state.get("sources") or []

    return {
        "answer": answer,
        "tools_used": tools_used,
        "sources": sources,
        "thread_id": thread_id,
    }


def build_graph():
    workflow = StateGraph(dict)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(TOOLS))
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")
    return workflow.compile()


GRAPH = build_graph()


def run_agent(query: str, thread_id: str | None = None) -> dict:
    thread_id = thread_id or "thread-001"

    if not has_llm_credentials():
        fallback = _fallback_answer(query)
        fallback["thread_id"] = thread_id
        return fallback

    initial_state = {
        "messages": [HumanMessage(content=query)],
        "tools_used": [],
        "answer": "",
        "sources": [],
        "thread_id": thread_id,
    }

    try:
        result = GRAPH.invoke(initial_state)
        final = _finalize_result(result, thread_id)
        if not final.get("tools_used") and _select_tools_for_query(query):
            fallback = _fallback_answer(query)
            final["answer"] = fallback["answer"]
            final["tools_used"] = fallback["tools_used"]
            final["sources"] = fallback["sources"]
        logger.info("Agent run complete for thread_id=%s", thread_id)
        return final
    except Exception as exc:  # pragma: no cover - safety fallback
        logger.exception("Agent execution failed: %s", exc)
        fallback = _fallback_answer(query)
        fallback["thread_id"] = thread_id
        return fallback


__all__ = ["run_agent", "build_graph", "GRAPH"]
