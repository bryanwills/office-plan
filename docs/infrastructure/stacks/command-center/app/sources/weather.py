"""Open-Meteo weather fetch."""

from __future__ import annotations

import os
from typing import Any

import httpx

OPEN_METEO = "https://api.open-meteo.com/v1/forecast"


async def fetch_weather() -> dict[str, Any] | None:
    lat = float(os.environ.get("WEATHER_LAT", "38.73"))
    lon = float(os.environ.get("WEATHER_LON", "-86.47"))
    place = os.environ.get("WEATHER_PLACE", "Spring Mill area")
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,apparent_temperature,precipitation_probability,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
        "temperature_unit": "fahrenheit",
        "timezone": "auto",
        "forecast_days": 1,
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(OPEN_METEO, params=params)
        resp.raise_for_status()
        data = resp.json()

    codes = {
        0: "Clear",
        1: "Mostly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Fog",
        51: "Drizzle",
        61: "Rain",
        63: "Rain",
        65: "Heavy rain",
        71: "Snow",
        80: "Showers",
        95: "Thunderstorm",
    }
    cur = data.get("current", {})
    daily = data.get("daily", {})
    code = int(cur.get("weather_code", 0))
    summary = codes.get(code, "Weather")
    high = daily.get("temperature_2m_max", [None])[0]
    low = daily.get("temperature_2m_min", [None])[0]
    precip = cur.get("precipitation_probability")
    if precip is None and daily.get("precipitation_probability_max"):
        precip = daily["precipitation_probability_max"][0]
    return {
        "place": place,
        "temp_f": cur.get("temperature_2m"),
        "feels_f": cur.get("apparent_temperature"),
        "summary": summary,
        "high_f": high,
        "low_f": low,
        "precip_pct": precip or 0,
    }