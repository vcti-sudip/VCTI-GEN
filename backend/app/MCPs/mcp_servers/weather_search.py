from ...core.logging import logger
from ...services.llms import get_llm
from ...core.config import settings

import json
import requests
import httpx
from fastmcp import FastMCP

_http_client = httpx.Client(timeout=20.0)

async def fetch_weather_data(endpoint: str, params: dict) -> dict:
    """Fetch data from WeatherAPI"""
    if not settings.WEATHER_API_KEY:
        raise ValueError("WEATHER_API_KEY environment variable is not set. Get your free key at https://www.weatherapi.com/signup.aspx")
    
    params["key"] = settings.WEATHER_API_KEY
    url = f"{settings.WEATHER_BASE_URL}/{endpoint}"
    
    try:
        response = await _http_client.get(url, params=params)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as e:
        raise Exception(f"Weather API request failed: {str(e)}")


async def register_weather_search_tool(mcp: FastMCP):
    """
    Registers the weather search tool with the given FastMCP instance.
    """
    @mcp.tool()
    def get_current_weather(location: str) -> str:
        """
        Get current weather conditions for a specific location.
        
        Provides real-time weather data including temperature, feels like, 
        humidity, wind speed, conditions, UV index, visibility, and more.
        
        Args:
            location: City name, ZIP code, coordinates (lat,lon), or IP address
            
        Returns:
            JSON string with current weather data
            
        Example:
            location="London" or location="90210" or location="48.8567,2.3508"
        """
        try:
            data = fetch_weather_data("current.json", {
                "q": location,
                "aqi": "yes"
            })
            
            current = data["current"]
            location_data = data["location"]
            
            result = {
                "location": {
                    "name": location_data["name"],
                    "region": location_data["region"],
                    "country": location_data["country"],
                    "localtime": location_data["localtime"],
                    "timezone": location_data["tz_id"]
                },
                "current": {
                    "temperature_c": current["temp_c"],
                    "temperature_f": current["temp_f"],
                    "feels_like_c": current["feelslike_c"],
                    "feels_like_f": current["feelslike_f"],
                    "condition": current["condition"]["text"],
                    "condition_icon": current["condition"]["icon"],
                    "humidity": current["humidity"],
                    "wind_kph": current["wind_kph"],
                    "wind_mph": current["wind_mph"],
                    "wind_direction": current["wind_dir"],
                    "wind_degree": current["wind_degree"],
                    "pressure_mb": current["pressure_mb"],
                    "precipitation_mm": current["precip_mm"],
                    "precipitation_in": current["precip_in"],
                    "visibility_km": current["vis_km"],
                    "visibility_miles": current["vis_miles"],
                    "uv_index": current["uv"],
                    "cloud_cover": current["cloud"],
                    "last_updated": current["last_updated"]
                }
            }
            
            # Add air quality if available
            if "air_quality" in current:
                result["air_quality"] = {
                    "co": current["air_quality"].get("co"),
                    "no2": current["air_quality"].get("no2"),
                    "o3": current["air_quality"].get("o3"),
                    "so2": current["air_quality"].get("so2"),
                    "pm2_5": current["air_quality"].get("pm2_5"),
                    "pm10": current["air_quality"].get("pm10"),
                    "us_epa_index": current["air_quality"].get("us-epa-index"),
                }
            
            return json.dumps(result, indent=2)
        
        except Exception as e:
            return json.dumps({"error": str(e)}, indent=2)



    @mcp.tool()
    def get_weather_forecast(location: str, days: int = 3) -> str:
        """
        Get weather forecast for a location.
        
        Supports up to 14 days of forecast data including daily and hourly forecasts,
        temperature ranges, precipitation chances, and astronomical data.
        
        Args:
            location: City name, ZIP code, coordinates (lat,lon), or IP address
            days: Number of forecast days (1-14, default: 3)
            
        Returns:
            JSON string with forecast data
            
        Example:
            location="New York", days=7
        """
        try:
            # Limit days to valid range
            days = max(1, min(int(days), 14))
            
            data = fetch_weather_data("forecast.json", {
                "q": location,
                "days": days,
                "aqi": "yes",
                "alerts": "yes"
            })
            
            location_data = data["location"]
            forecast_days = []
            
            for day in data["forecast"]["forecastday"]:
                day_data = {
                    "date": day["date"],
                    "date_epoch": day["date_epoch"],
                    "day": {
                        "max_temp_c": day["day"]["maxtemp_c"],
                        "max_temp_f": day["day"]["maxtemp_f"],
                        "min_temp_c": day["day"]["mintemp_c"],
                        "min_temp_f": day["day"]["mintemp_f"],
                        "avg_temp_c": day["day"]["avgtemp_c"],
                        "avg_temp_f": day["day"]["avgtemp_f"],
                        "condition": day["day"]["condition"]["text"],
                        "condition_icon": day["day"]["condition"]["icon"],
                        "max_wind_kph": day["day"]["maxwind_kph"],
                        "max_wind_mph": day["day"]["maxwind_mph"],
                        "total_precipitation_mm": day["day"]["totalprecip_mm"],
                        "total_precipitation_in": day["day"]["totalprecip_in"],
                        "total_snow_cm": day["day"]["totalsnow_cm"],
                        "avg_visibility_km": day["day"]["avgvis_km"],
                        "avg_visibility_miles": day["day"]["avgvis_miles"],
                        "avg_humidity": day["day"]["avghumidity"],
                        "chance_of_rain": day["day"]["daily_chance_of_rain"],
                        "chance_of_snow": day["day"]["daily_chance_of_snow"],
                        "uv_index": day["day"]["uv"],
                    },
                    "astro": {
                        "sunrise": day["astro"]["sunrise"],
                        "sunset": day["astro"]["sunset"],
                        "moonrise": day["astro"]["moonrise"],
                        "moonset": day["astro"]["moonset"],
                        "moon_phase": day["astro"]["moon_phase"],
                        "moon_illumination": day["astro"]["moon_illumination"],
                    }
                }
                forecast_days.append(day_data)
            
            result = {
                "location": {
                    "name": location_data["name"],
                    "region": location_data["region"],
                    "country": location_data["country"],
                    "timezone": location_data["tz_id"],
                    "localtime": location_data["localtime"]
                },
                "forecast": forecast_days
            }
            
            # Add alerts if available
            if "alerts" in data and "alert" in data["alerts"] and data["alerts"]["alert"]:
                result["alerts"] = [
                    {
                        "headline": alert["headline"],
                        "severity": alert["severity"],
                        "urgency": alert["urgency"],
                        "event": alert["event"],
                        "effective": alert["effective"],
                        "expires": alert["expires"],
                    }
                    for alert in data["alerts"]["alert"]
                ]
            
            return json.dumps(result, indent=2)
        
        except Exception as e:
            return json.dumps({"error": str(e)}, indent=2)


if __name__ == "__main__":
    mcp = FastMCP('weather_search')
    register_weather_search_tool(mcp)
    mcp.run(transport="streamable-http", port=8002)