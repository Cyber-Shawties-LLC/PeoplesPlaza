# app/event_weather.py

import json
from pathlib import Path
from app.weather_agent import get_weather_for_location
from app.location_utils import load_city_events # Use the standardized loader
from typing import Dict, Any, List

# DATA_DIR is no longer explicitly needed here since we use location_utils.load_city_events

async def get_event_recommendations_with_weather(tenant_id: str, lat: float, lon: float) -> Dict[str, Any]:
    """
    Combines weather conditions with local event suggestions based on the standardized
    data/events/{tenant_id}.json structure.
    
    Args:
        tenant_id: The ID of the city (e.g., 'atlanta_ga').
        lat: Latitude for weather lookup.
        lon: Longitude for weather lookup.
        
    Returns:
        A dictionary containing the weather and prioritized event suggestions.
    """
    
    # --- 1. Load Events using standardized utility ---
    try:
        # load_city_events returns the entire JSON file content
        loaded_data = load_city_events(tenant_id)
        # Extract the list of events from the 'events' key
        events: List[Dict[str, Any]] = loaded_data.get("events", [])
    except FileNotFoundError:
        return {
            "weather": {},
            "suggestions": [f"Error: Event data not found for tenant ID {tenant_id}."]
        }
    except Exception as e:
        return {
            "weather": {},
            "suggestions": [f"Error loading event data: {str(e)}"]
        }

    # --- 2. Get Weather Data (Asynchronous) ---
    try:
        weather = await get_weather_for_location(lat, lon)
    except Exception:
         return {
            "weather": {"error": "Could not retrieve live weather data."},
            "suggestions": [f"Weather service is unavailable. Found {len(events)} events, but cannot recommend by weather."]
        }

    temp = weather.get("temperature", {}).get("value")
    phrase = weather.get("phrase", "").lower()
    
    suggestions: List[str] = []
    
    # Set thresholds for basic recommendations
    is_rainy = "rain" in phrase or "shower" in phrase
    is_warm = temp and temp > 70
    is_cool = temp and temp < 60
    
    # --- 3. Generate Recommendations based on Weather and Category ---
    for event in events:
        event_name = event.get("name", "Unnamed Event")
        event_category = event.get("category", "").lower()
        
        # Scenario 1: Great Outdoor Weather
        if "outdoor" in event_category and not is_rainy and is_warm:
            suggestions.append(f"🟢 {event_name} — **Perfect outdoor weather!**")
        
        # Scenario 2: Bad Outdoor Weather (Suggest Indoor)
        elif "indoor" in event_category and (is_rainy or is_cool):
            suggestions.append(f"🔵 {event_name} — **Ideal indoor activity** (It's cool or rainy outside).")
        
        # Scenario 3: Outdoor but Neutral/Tolerable
        elif "outdoor" in event_category:
            suggestions.append(f"🟡 {event_name} — Bring a jacket, but the event is still **outdoors**.")
            
        # Scenario 4: Indoor/Civic/Neutral
        elif "indoor" in event_category or "civic" in event_category:
            suggestions.append(f"⚪ {event_name} — Weather neutral indoor or civic event.")
            
        else:
            suggestions.append(f"⚪ {event_name} — Activity status unknown.")

    return {
        "weather": weather,
        "suggestions": suggestions,
        "tenant_id": tenant_id,
        "event_count": len(events)
    }