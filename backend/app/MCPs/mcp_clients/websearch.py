from __future__ import annotations

from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.MCPs.mcp_clients.registry import get_server_config


async def load_tools() -> list[Any]:
    client = MultiServerMCPClient({"websearch": get_server_config("websearch")})
    return await client.get_tools()


async def search_web(query: str, max_results: int = 5) -> Any:
    tools = await load_tools()
    tool = next(tool for tool in tools if tool.name == "search_web")
    return await tool.ainvoke({"query": query, "num_results": max_results})
