from __future__ import annotations

from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.MCPs.mcp_clients.registry import get_server_config


async def load_tools() -> list[Any]:
    client = MultiServerMCPClient({"weather": get_server_config("weather")})
    return await client.get_tools()


async def get_weather(location: str) -> Any:
    tools = await load_tools()
    tool = next(tool for tool in tools if tool.name == "get_current_weather")
    return await tool.ainvoke({"location": location})
