from app.model_loader import ModelLoader 
from app.tool_agent import handle_tool_request
from app.weather_agent import (
    get_weather_for_location,
    weather_to_event_recommendations,
    recommend_outfit
)
from app.intents import classify_intent
from app.event_weather import get_event_recommendations_with_weather
import time

models = ModelLoader()

SUPPORTED_LANGUAGES = [
    "arabic", "french", "german", "hindi", "mandarin",
    "portuguese", "russian", "spanish", "swahili",
    "tagalog", "urdu", "vietnamese", "translate", "translation"
]

TOOL_KEYWORDS = [
    "weather", "forecast", "temperature",       # weather tools
    "event", "events", "calendar", "meeting",   # event tools
    "bus", "train", "transit", "schedule",      # transit tools
    "trash", "garbage", "recycling", "pickup",  # public works
    "alert", "flood", "emergency", "warning"    # alerts
]

def route_request(payload: dict) -> dict:
    user_input = payload.get("input", "")
    role = payload.get("role", "unknown")
    tenant_id = payload.get("tenant_id", "default")
    lat = payload.get("lat")
    lon = payload.get("lon")

    start_time = time.time()
    lowered = user_input.lower()
    intent = classify_intent(user_input)

    if intent == "weather":
        if lat is None or lon is None:
            return {
                "response": "I can get the weather, but I need your location (lat & lon).",
                "intent": "weather",
                "model_id": "weather-agent",
                "tenant_id": tenant_id,
                "user_role": role,
            }

        weather = __import__("asyncio").run(
            get_weather_for_location(lat, lon)
        )
        recs = weather_to_event_recommendations(weather)
        outfit = recommend_outfit(
            weather.get("temperature", {}).get("value"),
            weather.get("phrase", "")
        )
        end_time = time.time()
        return {
            "response": {
                "weather": weather,
                "recommendations": recs,
                "outfit": outfit
            },
            "intent": "weather",
            "model_id": "weather-agent",
            "tenant_id": tenant_id,
            "user_role": role,
            "response_time_ms": round((end_time - start_time) * 1000)
        }

    elif intent == "weather_events":
        if lat is None or lon is None:
            return {
                "response": "To give event suggestions with the weather, I need your location (lat & lon).",
                "intent": "weather_events",
                "model_id": "event-weather-agent",
                "tenant_id": tenant_id,
                "user_role": role,
            }

        city = tenant_id or "unknown"
        combined = __import__("asyncio").run(
            get_event_recommendations_with_weather(city, lat, lon)
        )

        end_time = time.time()
        return {
            "response": combined,
            "intent": "weather_events",
            "model_id": "event-weather-agent",
            "tenant_id": tenant_id,
            "user_role": role,
            "response_time_ms": round((end_time - start_time) * 1000)
        }

    if any(keyword in lowered for keyword in TOOL_KEYWORDS):
        tool_response = handle_tool_request(user_input, role)
        end_time = time.time()
        return {
            "response": tool_response.get("response"),
            "model_id": tool_response.get("tool"),
            "tenant_id": tool_response.get("city", tenant_id),
            "user_role": role,
            "response_time_ms": round((end_time - start_time) * 1000)
        }

    elif any(lang in lowered for lang in SUPPORTED_LANGUAGES):
        model_id = "penny-translate-agent"

    elif any(term in lowered for term in ["form", "upload", "document", "pdf"]):
        model_id = "penny-doc-agent"

    elif any(term in lowered for term in ["angry", "sentiment", "how do i feel"]):
        model_id = "penny-sentiment-agent"

    elif any(term in lowered for term in ["bias", "is this fair", "offensive"]):
        model_id = "penny-bias-checker"

    else:
        model_id = "penny-core-agent"

    model = models.get(model_id)
    if not model:
        return {
            "error": f"Model {model_id} not found in config.",
            "model_id": model_id
        }

    result = model.predict(user_input)
    end_time = time.time()

    return {
        "response": result,
        "model_id": model_id,
        "tenant_id": tenant_id,
        "user_role": role,
        "response_time_ms": round((end_time - start_time) * 1000)
    }