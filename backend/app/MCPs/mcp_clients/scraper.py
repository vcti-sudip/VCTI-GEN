from __future__ import annotations

from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.MCPs.mcp_clients.registry import get_server_config


async def load_tools() -> list[Any]:
    client = MultiServerMCPClient({"scraper": get_server_config("scraper")})
    return await client.get_tools()


async def scrape_url(url: str) -> Any:
    tools = await load_tools()
    tool = next(tool for tool in tools if tool.name == "scrape_url")
    return await tool.ainvoke({"url": url})
