from __future__ import annotations

import json

import httpx
from fastmcp import FastMCP

from app.core.config import settings


def _condition_from_code(code: int) -> str:
    conditions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Light rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Light snow",
        73: "Moderate snow",
        75: "Heavy snow",
        80: "Rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        95: "Thunderstorm",
    }
    return conditions.get(code, "Variable conditions")


async def _get_open_meteo_weather(location: str) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        requested = location.strip().lower()
        if requested in {"bangalore", "bengaluru"}:
            place = {"name": "Bangalore", "country": "India", "latitude": 12.9716, "longitude": 77.5946}
        else:
            geo_response = await client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": location, "count": 10, "language": "en", "format": "json"},
            )
            geo_response.raise_for_status()
            places = geo_response.json().get("results", [])
            if not places:
                return {"ok": False, "location": location, "error": "Location was not found."}
            place = max(places, key=lambda item: (item.get("name", "").lower() == requested, item.get("population", 0)))
        weather_response = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
                "timezone": "auto",
            },
        )
        weather_response.raise_for_status()
        current = weather_response.json()["current"]
        return {
            "ok": True,
            "location": place["name"],
            "country": place.get("country", ""),
            "temperature_c": current["temperature_2m"],
            "condition": _condition_from_code(current["weather_code"]),
            "humidity": current["relative_humidity_2m"],
            "wind_kph": current["wind_speed_10m"],
            "source": "Open-Meteo",
        }


def register_weather_search_tool(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_current_weather(location: str) -> str:
        """Get current temperature, condition, humidity, and wind for a location."""
        if not settings.weather_api_key:
            try:
                return json.dumps(await _get_open_meteo_weather(location))
            except Exception as exc:
                return json.dumps({"ok": False, "location": location, "error": f"Weather lookup failed: {exc}"})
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
    server.run(transport="streamable-http", host="0.0.0.0", port=8002)
