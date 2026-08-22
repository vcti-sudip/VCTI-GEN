from __future__ import annotations

import asyncio
from typing import Any, Literal

from app.services.llms import get_ollama_llm
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import create_react_agent

from app.MCPs.mcp_clients.registry import load_all_tools
from app.agents.checkpointer import get_checkpointer
from app.agents.nodes import decision_node, react_node
from app.core.logging import logger
from app.schemas.agent import AgentState


def route_after_decision(state: AgentState) -> Literal["react", "end"]:
    return "react" if state.get("route") == "react" else "end"

async def build_react_agent():
    tools = await load_all_tools()
    llm = get_ollama_llm()
    return create_react_agent(model=llm.bind_tools(tools), tools=tools)

async def build_graph(tools: list[Any], react_agent: Any | None = None) -> StateGraph[AgentState]:
    async def run_react_node(state: AgentState) -> dict[str, Any]:
        return await react_node(state, tools, react_agent)

    workflow = StateGraph(AgentState)
    workflow.add_node("decision", decision_node)
    workflow.add_node("react", run_react_node)
    workflow.add_edge(START, "decision")
    workflow.add_conditional_edges("decision", route_after_decision, {"react": "react", "end": END})
    workflow.add_edge("react", END)
    # Checkpoints capture the agent/workflow state after each graph step. The
    # caller supplies a conversation id as thread_id, which isolates recovery
    # state for one conversation from every other chat.
    return workflow.compile(checkpointer=await get_checkpointer())


async def arun_agent(
    query: str,
    thread_id: str | None = None,
    chat_history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    thread_id = thread_id or "thread-001"
    tools = await load_all_tools()
    llm = get_ollama_llm()
    react_agent = create_react_agent(
        model=llm.bind_tools(tools),
        tools=tools,
    )
    # PostgreSQL is the source of truth for LLM memory. It supplies one
    # summary and two complete exchanges; checkpoint state is intentionally
    # not replayed into the model so old chats never become an unbounded prompt.
    active_history = chat_history or []
    history = [
        HumanMessage(content=item["content"]) if item["role"] == "user"
        else SystemMessage(content=item["content"]) if item["role"] == "system"
        else AIMessage(content=item["content"])
        for item in active_history
    ]
    initial: AgentState = {
        "messages": history + [HumanMessage(content=query)],
        "tools_used": [],
        "answer": "",
        "sources": [],
        "thread_id": thread_id,
    }
    try:
        graph = await build_graph(tools, react_agent)
        result = await graph.ainvoke(
            initial,
            config={"configurable": {"thread_id": thread_id}},
        )
        answer = result.get("answer") or "The agent did not return a response."
        return {
            "answer": answer,
            "tools_used": result.get("tools_used", []),
            "sources": result.get("sources", []),
            "thread_id": thread_id,
        }
    except Exception as exc:
        logger.exception("Agent execution failed: %s", exc)
        answer = "I could not complete the request because the agent workflow failed."
        return {
            "answer": answer,
            "tools_used": [],
            "sources": [],
            "thread_id": thread_id,
        }

def run_agent(
    query: str,
    thread_id: str | None = None,
    chat_history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return asyncio.run(arun_agent(query, thread_id, chat_history))


ask_agent = run_agent

if __name__ == "__main__":
    # Example usage
    query = "What is the weather in Bangalore?"
    result = run_agent(query)
    print(result)
