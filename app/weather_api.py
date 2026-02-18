import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx


class WeatherApiError(Exception):
    pass


@dataclass
class CityData:
    name: str
    lat: float
    lon: float


class OpenWeatherClient:
    base = "https://api.openweathermap.org"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=15.0)

    async def close(self) -> None:
        await self.client.aclose()

    async def geocode_city(self, city: str) -> CityData:
        resp = await self.client.get(
            f"{self.base}/geo/1.0/direct",
            params={"q": city, "limit": 1, "appid": self.api_key},
        )
        if resp.status_code != 200:
            raise WeatherApiError("Failed to geocode city")
        data = resp.json()
        if not data:
            raise WeatherApiError("City not found")
        top = data[0]
        name = top.get("name", city)
        return CityData(name=name, lat=float(top["lat"]), lon=float(top["lon"]))

    async def reverse_geocode(self, lat: float, lon: float) -> CityData:
        resp = await self.client.get(
            f"{self.base}/geo/1.0/reverse",
            params={"lat": lat, "lon": lon, "limit": 1, "appid": self.api_key},
        )
        if resp.status_code != 200:
            raise WeatherApiError("Failed to reverse geocode")
        data = resp.json()
        if not data:
            return CityData(name=f"{lat:.3f},{lon:.3f}", lat=lat, lon=lon)
        top = data[0]
        return CityData(name=top.get("name", "Unknown"), lat=lat, lon=lon)

    async def one_call(self, lat: float, lon: float) -> dict[str, Any]:
        # Free-plan compatible aggregate:
        # - OpenWeather: current + hourly
        # - Open-Meteo: daily 7-day forecast fallback/improvement
        current_req = self.client.get(
            f"{self.base}/data/2.5/weather",
            params={
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric",
            },
        )
        forecast_req = self.client.get(
            f"{self.base}/data/2.5/forecast",
            params={
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric",
            },
        )
        daily_req = self.client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
                "timezone": "auto",
                "forecast_days": 7,
            },
        )
        current_resp, forecast_resp, daily_resp = await asyncio.gather(current_req, forecast_req, daily_req)
        if current_resp.status_code != 200 or forecast_resp.status_code != 200:
            raise WeatherApiError("Failed to fetch weather")

        current_raw = current_resp.json()
        forecast_raw = forecast_resp.json()
        timezone_offset = int(current_raw.get("timezone", 0))

        current = {
            "dt": int(current_raw.get("dt", 0)),
            "temp": float(current_raw.get("main", {}).get("temp", 0)),
            "feels_like": float(current_raw.get("main", {}).get("feels_like", 0)),
            "pressure": int(current_raw.get("main", {}).get("pressure", 0)),
            "humidity": int(current_raw.get("main", {}).get("humidity", 0)),
            "visibility": int(current_raw.get("visibility", 0)),
            "wind_speed": float(current_raw.get("wind", {}).get("speed", 0)),
            "sunrise": int(current_raw.get("sys", {}).get("sunrise", 0)),
            "sunset": int(current_raw.get("sys", {}).get("sunset", 0)),
            "weather": current_raw.get("weather", []),
        }

        forecast_list = forecast_raw.get("list", []) or []
        hourly = [
            {
                "dt": int(item.get("dt", 0)),
                "temp": float(item.get("main", {}).get("temp", 0)),
                "pop": float(item.get("pop", 0.0)),
                "weather": item.get("weather", []),
            }
            for item in forecast_list
        ]

        # Build up to 7 daily entries from 3-hour forecast points.
        daily = []
        if daily_resp.status_code == 200:
            meteo = daily_resp.json().get("daily", {})
            dates = meteo.get("time", []) or []
            mins = meteo.get("temperature_2m_min", []) or []
            maxs = meteo.get("temperature_2m_max", []) or []
            pops = meteo.get("precipitation_probability_max", []) or []
            codes = meteo.get("weather_code", []) or []
            length = min(len(dates), len(mins), len(maxs), len(pops), len(codes), 7)
            for i in range(length):
                # Convert local-date noon to UTC ts so existing formatter works with timezone_offset.
                local_noon = int(datetime.strptime(dates[i], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()) + 12 * 3600
                dt_utc = local_noon - timezone_offset
                daily.append(
                    {
                        "dt": int(dt_utc),
                        "temp": {"min": float(mins[i]), "max": float(maxs[i])},
                        "pop": float(pops[i]) / 100.0,
                        "weather": [{"description": _meteo_weather_desc(int(codes[i]))}],
                    }
                )

        if not daily:
            grouped: dict[str, list[dict[str, Any]]] = {}
            for item in forecast_list:
                dt = int(item.get("dt", 0)) + timezone_offset
                key = datetime.fromtimestamp(dt, tz=timezone.utc).strftime("%Y-%m-%d")
                grouped.setdefault(key, []).append(item)
            for day_key in sorted(grouped.keys())[:7]:
                points = grouped[day_key]
                temps_min = [float(p.get("main", {}).get("temp_min", p.get("main", {}).get("temp", 0))) for p in points]
                temps_max = [float(p.get("main", {}).get("temp_max", p.get("main", {}).get("temp", 0))) for p in points]
                pops = [float(p.get("pop", 0.0)) for p in points]

                def dist_to_midday(p: dict[str, Any]) -> int:
                    ts = int(p.get("dt", 0)) + timezone_offset
                    hour = datetime.fromtimestamp(ts, tz=timezone.utc).hour
                    return abs(hour - 12)

                desc_point = sorted(points, key=dist_to_midday)[0]
                daily.append(
                    {
                        "dt": int(desc_point.get("dt", 0)),
                        "temp": {
                            "min": min(temps_min) if temps_min else 0.0,
                            "max": max(temps_max) if temps_max else 0.0,
                        },
                        "pop": max(pops) if pops else 0.0,
                        "weather": desc_point.get("weather", []),
                    }
                )

        return {
            "timezone_offset": timezone_offset,
            "current": current,
            "hourly": hourly,
            "daily": daily,
            "alerts": [],
        }

    async def air_quality(self, lat: float, lon: float) -> dict[str, Any]:
        resp = await self.client.get(
            f"{self.base}/data/2.5/air_pollution",
            params={"lat": lat, "lon": lon, "appid": self.api_key},
        )
        if resp.status_code != 200:
            raise WeatherApiError("Failed to fetch AQI")
        data = resp.json()
        items = data.get("list") or []
        return items[0] if items else {"main": {"aqi": 0}}


def _meteo_weather_desc(code: int) -> str:
    mapping = {
        0: "clear sky",
        1: "mainly clear",
        2: "partly cloudy",
        3: "overcast",
        45: "fog",
        48: "depositing rime fog",
        51: "light drizzle",
        53: "moderate drizzle",
        55: "dense drizzle",
        56: "light freezing drizzle",
        57: "dense freezing drizzle",
        61: "slight rain",
        63: "moderate rain",
        65: "heavy rain",
        66: "light freezing rain",
        67: "heavy freezing rain",
        71: "slight snow",
        73: "moderate snow",
        75: "heavy snow",
        77: "snow grains",
        80: "slight rain showers",
        81: "moderate rain showers",
        82: "violent rain showers",
        85: "slight snow showers",
        86: "heavy snow showers",
        95: "thunderstorm",
        96: "thunderstorm with slight hail",
        99: "thunderstorm with heavy hail",
    }
    return mapping.get(code, "unknown")
