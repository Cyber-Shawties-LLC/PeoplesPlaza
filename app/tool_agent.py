# app/tool_agent.py

from app.weather_agent import (
    get_weather_for_location,
    weather_to_event_recommendations,
    recommend_outfit
)
from app.location_utils import extract_city_name, load_city_events, load_city_resources
from typing import Optional, Dict, Any
# Removed asyncio import as asyncio.run() is replaced by await

# CRITICAL FIX: Changed from 'def' to 'async def'
async def handle_tool_request(user_input: str, role: str = "unknown", lat: Optional[float] = None, lon: Optional[float] = None) -> Dict[str, Any]:
    """
    Handles tool-based actions: weather, events, transit, trash, alerts, by loading and processing
    local civic data and real-time weather information.
    """

    lowered = user_input.lower()
    city_name = extract_city_name(user_input)
    # Standardize tenant ID (e.g., "Atlanta" -> "atlanta_ga")
    tenant_id = f"{city_name.lower().replace(' ', '_')}_ga" # Using '_ga' as fallback, you should refine city_name extraction to get state.

    # ------------------------------------------------------------
    # 🌤️ REAL WEATHER TOOL (ASYNC FIX APPLIED)
    # ------------------------------------------------------------

    if "weather" in lowered or "forecast" in lowered or "temperature" in lowered:

        if lat is None or lon is None:
            return {
                "tool": "weather",
                "city": city_name,
                "response": "To get your current weather, I need your location (latitude & longitude)."
            }

        try:
            # CRITICAL FIX: Use 'await' instead of 'asyncio.run()'
            weather = await get_weather_for_location(lat, lon) 
        except Exception as e:
            # Placeholder for proper logging
            print(f"Weather agent error: {e}")
            return {
                "tool": "weather",
                "city": city_name,
                "response": "I could not retrieve the current weather forecast."
            }


        recommendations = weather_to_event_recommendations(weather)

        temp = weather.get("temperature", {}).get("value")
        phrase = weather.get("phrase", "")
        outfit = recommend_outfit(temp, phrase)

        return {
            "tool": "weather",
            "city": city_name,
            "response": {
                "weather": weather,
                "recommendations": recommendations,
                "outfit": outfit
            }
        }

    # ------------------------------------------------------------
    # 📅 CIVIC EVENTS (Integration with data/events/)
    # ------------------------------------------------------------

    if "events" in lowered or "meetings" in lowered or "city hall" in lowered:
        
        try:
            # Load structured event data using the new utility function
            event_data = load_city_events(tenant_id)
            num_events = len(event_data.get("events", []))
            
            # Placeholder: The full event logic would filter/sort the events here.
            # For now, we confirm data loading success.
            top_event_name = event_data["events"][0]["name"] if num_events > 0 else "N/A"

            return {
                "tool": "civic_events",
                "city": city_name,
                "tenant_id": tenant_id,
                "response": f"Found {num_events} upcoming events for {city_name}. For example: '{top_event_name}'. The full list is attached.",
                "data": event_data
            }
        
        except FileNotFoundError:
            return {
                "tool": "civic_events",
                "city": city_name,
                "response": f"Event data file for {city_name} is not yet available in the data/events/ directory."
            }
        except Exception:
             return {
                "tool": "civic_events",
                "city": city_name,
                "response": f"Could not load or parse the event data for {city_name}."
            }


    # ------------------------------------------------------------
    # ♻️ TRASH/TRANSIT/EMERGENCY (Integration with data/resources/)
    # ------------------------------------------------------------
    
    # Check for Resource-based queries (Trash, Transit, Emergency)
    resource_query_map = {
        "trash": "trash_and_recycling",
        "recycling": "trash_and_recycling",
        "garbage": "trash_and_recycling",
        "bus": "transit",
        "train": "transit",
        "schedule": "transit",
        "alert": "emergency",
        "warning": "emergency",
        "non emergency": "emergency"
    }
    
    resource_key = next((resource_query_map[key] for key in resource_query_map if key in lowered), None)

    if resource_key:
        try:
            # Load structured resource data using the new utility function
            resource_data = load_city_resources(tenant_id)
            service_info = resource_data["services"].get(resource_key, {})
            
            if service_info:
                # Provide key information based on the resource type
                if resource_key == "trash_and_recycling":
                    summary = f"Trash schedule for {city_name}: {service_info.get('pickup_days', 'Varies by address.')} Check the official link for details."
                elif resource_key == "transit":
                    provider = service_info.get('provider', 'The local transit authority')
                    summary = f"The main transit provider is {provider}. Use the provided links to find routes and planning tools."
                elif resource_key == "emergency":
                    non_emergency = service_info.get('non_emergency_phone', 'N/A')
                    summary = f"For non-emergency police or civic issues, call {non_emergency}. Always call 911 for life threatening emergencies."
                else:
                    summary = "Information found, but the tool is not fully implemented."
                
                return {
                    "tool": resource_key,
                    "city": city_name,
                    "tenant_id": tenant_id,
                    "response": summary,
                    "data": service_info
                }
            
            return {
                "tool": resource_key,
                "city": city_name,
                "response": f"Resource information for {resource_key.replace('_', ' ')} in {city_name} is not available in the resource file."
            }

        except FileNotFoundError:
            return {
                "tool": "resource_loader",
                "city": city_name,
                "response": f"Resource data file for {city_name} is missing from the data/ directory."
            }
        except Exception:
             return {
                "tool": "resource_loader",
                "city": city_name,
                "response": f"Could not load or parse the resource data for {city_name}."
            }


    # ------------------------------------------------------------
    # ❓ UNKNOWN FALLBACK
    # ------------------------------------------------------------

    return {
        "tool": "unknown",
        "city": city_name,
        "response": "I'm not sure which civic service you're asking about — try asking about weather, events, trash, or transit!"
    }