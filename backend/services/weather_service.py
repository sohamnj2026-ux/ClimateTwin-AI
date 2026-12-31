import os
import time
import requests
from datetime import datetime

# Predefined coordinates for major Indian agricultural states & regions
INDIAN_REGIONS = {
    "maharashtra": {"lat": 19.7515, "lon": 75.7139, "name": "Maharashtra", "state": "Maharashtra"},
    "madhya pradesh": {"lat": 22.9734, "lon": 78.6569, "name": "Madhya Pradesh", "state": "Madhya Pradesh"},
    "gujarat": {"lat": 22.2587, "lon": 71.1924, "name": "Gujarat", "state": "Gujarat"},
    "karnataka": {"lat": 15.3173, "lon": 75.7139, "name": "Karnataka", "state": "Karnataka"},
    "rajasthan": {"lat": 27.0238, "lon": 74.2179, "name": "Rajasthan", "state": "Rajasthan"},
    "punjab": {"lat": 31.1471, "lon": 75.3412, "name": "Punjab", "state": "Punjab"},
    "haryana": {"lat": 29.0588, "lon": 76.0856, "name": "Haryana", "state": "Haryana"},
    "uttar pradesh": {"lat": 26.8467, "lon": 80.9462, "name": "Uttar Pradesh", "state": "Uttar Pradesh"},
    "andhra pradesh": {"lat": 15.9129, "lon": 79.7400, "name": "Andhra Pradesh", "state": "Andhra Pradesh"},
    "tamil nadu": {"lat": 11.1271, "lon": 78.6569, "name": "Tamil Nadu", "state": "Tamil Nadu"},
    "telangana": {"lat": 18.1124, "lon": 79.0193, "name": "Telangana", "state": "Telangana"},
    "bihar": {"lat": 25.0961, "lon": 85.3131, "name": "Bihar", "state": "Bihar"},
    "west bengal": {"lat": 22.9868, "lon": 87.8550, "name": "West Bengal", "state": "West Bengal"},
    "odisha": {"lat": 20.9517, "lon": 85.0985, "name": "Odisha", "state": "Odisha"},
}

WMO_WEATHER_CODES = {
    0: ("Clear sky", "☀️"),
    1: ("Mainly clear", "🌤️"),
    2: ("Partly cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Foggy", "🌫️"),
    48: ("Depositing rime fog", "🌫️"),
    51: ("Light drizzle", "🌦️"),
    53: ("Moderate drizzle", "🌦️"),
    55: ("Dense drizzle", "🌧️"),
    61: ("Slight rain", "🌧️"),
    63: ("Moderate rain", "🌧️"),
    65: ("Heavy rain", "🌧️"),
    71: ("Slight snow", "🌨️"),
    73: ("Moderate snow", "🌨️"),
    75: ("Heavy snow", "❄️"),
    80: ("Slight rain showers", "🌦️"),
    81: ("Moderate rain showers", "🌧️"),
    82: ("Violent rain showers", "⛈️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm with hail", "⛈️"),
    99: ("Severe thunderstorm with hail", "⛈️")
}

# In-memory cache: (lat, lon) -> (timestamp, data)
_WEATHER_CACHE = {}
CACHE_TTL_SECONDS = 900  # 15 minutes


def get_weather_description(code):
    return WMO_WEATHER_CODES.get(code, ("Variable conditions", "🌤️"))


def resolve_coordinates(location_name):
    """Resolve location string to latitude, longitude, and display name."""
    if not location_name or not isinstance(location_name, str):
        return INDIAN_REGIONS["maharashtra"]

    clean_name = location_name.strip().lower()

    if clean_name in INDIAN_REGIONS:
        return INDIAN_REGIONS[clean_name]

    # Partial search in predefined regions
    for key, data in INDIAN_REGIONS.items():
        if key in clean_name or clean_name in key:
            return data

    # Try Open-Meteo Geocoding API for custom district or city names
    try:
        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {
            "name": location_name.strip(),
            "count": 1,
            "language": "en",
            "format": "json"
        }
        res = requests.get(url, params=params, timeout=4)
        if res.status_code == 200:
            results = res.json().get("results")
            if results and len(results) > 0:
                first = results[0]
                return {
                    "lat": round(first.get("latitude"), 4),
                    "lon": round(first.get("longitude"), 4),
                    "name": first.get("name", location_name),
                    "state": first.get("admin1", location_name)
                }
    except Exception as err:
        print(f"Geocoding lookup failed for {location_name}: {err}")

    # Fallback to Maharashtra
    return INDIAN_REGIONS["maharashtra"]


def get_weather(location=None, lat=None, lon=None):
    """
    Fetches real-time weather and 7-day forecast from Open-Meteo API.
    Includes current temperature, humidity, precipitation, and daily forecasts.
    Falls back gracefully to simulated conditions if offline.
    """
    coords = None
    if lat is not None and lon is not None:
        try:
            coords = {
                "lat": round(float(lat), 4),
                "lon": round(float(lon), 4),
                "name": location or f"{lat:.2f}, {lon:.2f}",
                "state": location or "Custom Location"
            }
        except (ValueError, TypeError):
            coords = resolve_coordinates(location or "Maharashtra")
    else:
        coords = resolve_coordinates(location or "Maharashtra")

    cache_key = (coords["lat"], coords["lon"])
    now = time.time()

    if cache_key in _WEATHER_CACHE:
        cached_time, cached_data = _WEATHER_CACHE[cache_key]
        if now - cached_time < CACHE_TTL_SECONDS:
            return cached_data

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": coords["lat"],
        "longitude": coords["lon"],
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "precipitation,"
            "rain,"
            "weather_code,"
            "wind_speed_10m"
        ),
        "daily": (
            "weather_code,"
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum,"
            "precipitation_probability_max"
        ),
        "timezone": "auto"
    }

    try:
        response = requests.get(url, params=params, timeout=6)
        if response.status_code == 200:
            data = response.json()
            current_raw = data.get("current", {})
            daily_raw = data.get("daily", {})

            weather_code = int(current_raw.get("weather_code", 0))
            condition_desc, condition_icon = get_weather_description(weather_code)

            # Build 7-day forecast array
            forecast_days = []
            dates = daily_raw.get("time", [])
            max_temps = daily_raw.get("temperature_2m_max", [])
            min_temps = daily_raw.get("temperature_2m_min", [])
            precip_sums = daily_raw.get("precipitation_sum", [])
            precip_probs = daily_raw.get("precipitation_probability_max", [])
            w_codes = daily_raw.get("weather_code", [])

            for i in range(len(dates)):
                w_code = int(w_codes[i]) if i < len(w_codes) else 0
                desc, icon = get_weather_description(w_code)
                forecast_days.append({
                    "date": dates[i],
                    "temp_max": round(max_temps[i], 1) if i < len(max_temps) else 30.0,
                    "temp_min": round(min_temps[i], 1) if i < len(min_temps) else 20.0,
                    "precipitation_sum": round(precip_sums[i], 1) if i < len(precip_sums) else 0.0,
                    "precipitation_probability": int(precip_probs[i]) if i < len(precip_probs) and precip_probs[i] is not None else 0,
                    "weather_code": w_code,
                    "condition": desc,
                    "icon": icon
                })

            # Calculate estimated 7-day total precipitation for farming planning
            seven_day_rainfall = round(sum(d["precipitation_sum"] for d in forecast_days), 1)

            result = {
                "success": True,
                "source": "open-meteo",
                "location": coords["name"],
                "state": coords["state"],
                "coordinates": {
                    "latitude": coords["lat"],
                    "longitude": coords["lon"]
                },
                "current": {
                    "temperature": round(float(current_raw.get("temperature_2m", 28.0)), 1),
                    "apparent_temperature": round(float(current_raw.get("apparent_temperature", 28.0)), 1),
                    "humidity": int(current_raw.get("relative_humidity_2m", 60)),
                    "precipitation": round(float(current_raw.get("precipitation", 0.0)), 2),
                    "rain": round(float(current_raw.get("rain", 0.0)), 2),
                    "wind_speed": round(float(current_raw.get("wind_speed_10m", 10.0)), 1),
                    "weather_code": weather_code,
                    "condition": condition_desc,
                    "icon": condition_icon,
                    "timestamp": current_raw.get("time", datetime.now().isoformat())
                },
                "forecast": forecast_days,
                "seven_day_rainfall": seven_day_rainfall,
                "cached_at": now
            }

            _WEATHER_CACHE[cache_key] = (now, result)
            return result

    except Exception as err:
        print(f"Live weather fetch failed ({coords['name']}): {err}. Using simulated baseline.")

    # Graceful fallback to simulated conditions
    return build_fallback_weather(coords)


def build_fallback_weather(coords):
    """Provides a realistic fallback weather payload if external API is unreachable."""
    return {
        "success": True,
        "source": "fallback",
        "location": coords["name"],
        "state": coords["state"],
        "coordinates": {
            "latitude": coords["lat"],
            "longitude": coords["lon"]
        },
        "current": {
            "temperature": 29.0,
            "apparent_temperature": 30.5,
            "humidity": 68,
            "precipitation": 2.4,
            "rain": 2.4,
            "wind_speed": 12.0,
            "weather_code": 2,
            "condition": "Partly cloudy",
            "icon": "⛅",
            "timestamp": datetime.now().isoformat()
        },
        "forecast": [
            {"date": "Day 1", "temp_max": 31.0, "temp_min": 22.0, "precipitation_sum": 0.0, "precipitation_probability": 15, "condition": "Partly cloudy", "icon": "⛅"},
            {"date": "Day 2", "temp_max": 30.5, "temp_min": 22.5, "precipitation_sum": 3.2, "precipitation_probability": 45, "condition": "Slight rain", "icon": "🌧️"},
            {"date": "Day 3", "temp_max": 29.0, "temp_min": 21.0, "precipitation_sum": 12.5, "precipitation_probability": 70, "condition": "Moderate rain", "icon": "🌧️"},
            {"date": "Day 4", "temp_max": 28.5, "temp_min": 21.0, "precipitation_sum": 8.0, "precipitation_probability": 60, "condition": "Rain showers", "icon": "🌦️"},
            {"date": "Day 5", "temp_max": 30.0, "temp_min": 22.0, "precipitation_sum": 1.0, "precipitation_probability": 25, "condition": "Mainly clear", "icon": "🌤️"},
            {"date": "Day 6", "temp_max": 31.5, "temp_min": 23.0, "precipitation_sum": 0.0, "precipitation_probability": 10, "condition": "Clear sky", "icon": "☀️"},
            {"date": "Day 7", "temp_max": 32.0, "temp_min": 23.5, "precipitation_sum": 0.0, "precipitation_probability": 10, "condition": "Clear sky", "icon": "☀️"},
        ],
        "seven_day_rainfall": 24.7,
        "cached_at": time.time()
    }
