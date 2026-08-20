from __future__ import annotations

from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.MCPs.mcp_clients.registry import get_server_config


async def load_tools() -> list[Any]:
    client = MultiServerMCPClient({"rag": get_server_config("rag")})
    return await client.get_tools()


async def search_rag(query: str, top_k: int = 3) -> Any:
    tools = await load_tools()
    tool = next(tool for tool in tools if tool.name == "rag_search")
    return await tool.ainvoke({"query": query, "top_k": top_k})
