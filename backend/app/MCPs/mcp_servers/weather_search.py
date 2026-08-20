from __future__ import annotations

import json

import httpx
from fastmcp import FastMCP

from app.core.config import settings


def register_weather_search_tool(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_current_weather(location: str) -> str:
        """Get current temperature, condition, humidity, and wind for a location."""
        if not settings.weather_api_key:
            return json.dumps({"ok": False, "location": location, "error": "WEATHER_API_KEY is not configured."})
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(
                    f"{settings.weather_base_url}/current.json",
                    params={"key": settings.weather_api_key, "q": location, "aqi": "no"},
                )
                response.raise_for_status()
            data = response.json()
            current = data["current"]
            place = data["location"]
            return json.dumps({"ok": True, "location": place["name"], "country": place["country"], "temperature_c": current["temp_c"], "condition": current["condition"]["text"], "humidity": current["humidity"], "wind_kph": current["wind_kph"]})
        except Exception as exc:
            return json.dumps({"ok": False, "location": location, "error": str(exc)})


if __name__ == "__main__":
    server = FastMCP("weather")
    register_weather_search_tool(server)
    server.run(transport="streamable-http", port=8002)
