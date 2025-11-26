import os
import httpx

# ============================================================
# Azure Maps Weather Configuration
# ============================================================

AZURE_MAPS_KEY = os.getenv("AZURE_MAPS_KEY")

if not AZURE_MAPS_KEY:
    raise RuntimeError("AZURE_MAPS_KEY is not set in environment variables.")

AZURE_WEATHER_URL = "https://atlas.microsoft.com/weather/currentConditions/json"

# ============================================================
# Real-time Weather from Azure Maps
# ============================================================

async def get_weather_for_location(lat: float, lon: float) -> dict:
    """
    Fetches real-time weather from Azure Maps.
    Returns the most relevant weather object.
    """
    params = {
        "api-version": "1.0",
        "query": f"{lat},{lon}",
        "subscription-key": AZURE_MAPS_KEY,
        "details": "true",
        "language": "en-US",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(AZURE_WEATHER_URL, params=params)
        response.raise_for_status()
        data = response.json()

    # Azure Maps returns: {"results": [ {...weather data...} ]}
    if "results" in data and len(data["results"]) > 0:
        return data["results"][0]

    return data  # fallback if structure changes

# ============================================================
# Outfit Recommendation Logic (KEEPING THIS — IT’S 🔥)
# ============================================================

def recommend_outfit(high_temp: float, condition: str) -> str:
    condition = condition.lower()

    if "rain" in condition or "storm" in condition:
        return "Bring an umbrella or rain jacket."
    if high_temp >= 85:
        return "Light clothes, sunscreen, and stay hydrated."
    if high_temp >= 72:
        return "T-shirt and jeans or a casual dress."
    if high_temp >= 60:
        return "A hoodie or light jacket."
    return "Bundle up — sweater or coat recommended."

# ============================================================
# Event Recommendations Based on Weather
# ============================================================

def weather_to_event_recommendations(weather: dict) -> list:
    """
    Suggest local events or activity types based on weather.
    """

    condition = (weather.get("phrase") or "").lower()
    temp = weather.get("temperature", {}).get("value")

    recs = []

    if "rain" in condition or "storm" in condition:
        recs.append({
            "type": "indoor",
            "suggestions": [
                "Visit a library",
                "Check out a community center event",
                "Find an indoor workshop or class"
            ],
            "reason": "Rainy or stormy weather makes indoor events ideal."
        })

    elif temp is not None and temp >= 75:
        recs.append({
            "type": "outdoor",
            "suggestions": [
                "Visit a park",
                "Check out a farmers market",
                "Look for outdoor concerts or festivals"
            ],
            "reason": "Warm weather is great for outdoor activities."
        })

    else:
        recs.append({
            "type": "neutral",
            "suggestions": [
                "Browse local events",
                "Visit a museum",
                "Walk around a local plaza or downtown"
            ],
            "reason": "Mild weather gives flexible options."
        })

    return recs