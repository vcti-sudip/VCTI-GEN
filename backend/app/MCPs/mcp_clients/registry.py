from __future__ import annotations

import json
import asyncio
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.logging import logger


_CONFIG_PATH = Path(__file__).resolve().parents[1] / "mcp_config.json"


def get_server_config(name: str) -> dict[str, Any]:
    config = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
    if name not in config:
        raise KeyError(f"Unknown MCP server: {name}")
    server = dict(config[name])
    server["url"] = _server_urls()[name]
    return server


async def load_all_tools() -> list[Any]:
    from app.MCPs.mcp_clients.file_sys import load_tools as load_filesystem_tools
    from app.MCPs.mcp_clients.rag_cli import load_tools as load_rag_tools
    from app.MCPs.mcp_clients.scraper import load_tools as load_scraper_tools
    from app.MCPs.mcp_clients.weather import load_tools as load_weather_tools
    from app.MCPs.mcp_clients.websearch import load_tools as load_websearch_tools

    results = await asyncio.gather(
        load_filesystem_tools(),
        load_weather_tools(),
        load_websearch_tools(),
        load_rag_tools(),
        load_scraper_tools(),
        return_exceptions=True,
    )
    for server_name, result in zip(("filesystem", "weather", "websearch", "rag", "scraper"), results):
        if isinstance(result, Exception):
            logger.warning("Could not load tools from MCP server '%s': %s", server_name, result)

    return [tool for result in results if isinstance(result, list) for tool in result]


async def load_tools_by_server() -> dict[str, list[Any]]:
    from langchain_mcp_adapters.client import MultiServerMCPClient

    server_configs = get_server_config_map()
    clients = [MultiServerMCPClient({name: config}) for name, config in server_configs.items()]
    loaded = await asyncio.gather(*(client.get_tools() for client in clients), return_exceptions=True)
    return {
        name: tools if isinstance(tools, list) else []
        for name, tools in zip(server_configs, loaded)
    }


def get_server_config_map() -> dict[str, Any]:
    config = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
    urls = _server_urls()
    return {name: {**server, "url": urls[name]} for name, server in config.items()}


def _server_urls() -> dict[str, str]:
    return {
        "filesystem": settings.mcp_filesystem_url,
        "weather": settings.mcp_weather_url,
        "websearch": settings.mcp_websearch_url,
        "rag": settings.mcp_rag_url,
        "scraper": settings.mcp_scraper_url,
    }
