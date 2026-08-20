from __future__ import annotations

from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.MCPs.mcp_clients.registry import get_server_config


async def load_tools() -> list[Any]:
    client = MultiServerMCPClient({"filesystem": get_server_config("filesystem")})
    return await client.get_tools()


async def search_files(directory: str, recursive: bool = False, extension: str | None = None) -> Any:
    tools = await load_tools()
    tool = next(tool for tool in tools if tool.name == "list_files")
    return await tool.ainvoke({"directory": directory, "recursive": recursive, "extension": extension})
