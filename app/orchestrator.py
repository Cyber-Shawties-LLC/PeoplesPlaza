# app/orchestrator.py

from app.intents import classify_intent
from app.weather_agent import get_weather_for_location
from app.event_weather import get_event_recommendations_with_weather
from app.tool_agent import handle_tool_request
from app.location_utils import extract_city_name
from models.translation.translation_utils import translate_text
from models.sentiment.sentiment_utils import get_sentiment_analysis
from models.bias.bias_utils import check_bias
from models.gemma.gemma_utils import generate_response
from typing import Dict, Any, Optional, Union

# Define the model ID for the core LLM used for general replies
CORE_MODEL_ID = "penny-core-agent"


async def run_orchestrator(message: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Main decision-making brain of Penny.
    Routes the request to the correct agent function based on the classified intent.
    """

    if context is None:
        context = {}

    # STEP 1 — Detect intent
    intent = classify_intent(message)
    
    # Extract tenant_id from the context (e.g., from lat/lon or a user-specified city)
    # The payload from router.py should include the tenant_id if available.
    tenant_id = context.get("tenant_id")
    lat = context.get("lat")
    lon = context.get("lon")
    
    # Fallback to general city extraction if tenant_id is missing
    if not tenant_id or tenant_id == "unknown":
        tenant_id = extract_city_name(message)


    # ============================================================
    # 🗣️ DIRECT MODEL AGENTS (Translation, Sentiment, Bias)
    # These do not need tool_agent.py as they run inference directly.
    # ============================================================

    if intent == "translation":
        # Placeholder: In a real app, you would parse source/target languages from 'message'
        # For now, we assume a generic EN -> ES translation or use context if available
        source_lang = context.get("source_lang", "eng_Latn")
        target_lang = context.get("target_lang", "spa_Latn")
        
        result = await translate_text(message, source_lang, target_lang)
        return {
            "intent": intent,
            "reply": result.get("translated_text"),
            "data": result,
            "model_id": "penny-translate-agent"
        }

    if intent == "sentiment_analysis":
        result = await get_sentiment_analysis(message)
        return {
            "intent": intent,
            "reply": f"The overall sentiment detected is: {result.get('label')}. Confidence: {result.get('score'):.2f}.",
            "data": result,
            "model_id": "penny-sentiment-agent"
        }
    
    if intent == "bias_detection":
        result = await check_bias(message)
        top_bias = result.get("analysis", [{}])[0]
        
        reply = f"The most likely bias detected is: '{top_bias.get('label')}' (Score: {top_bias.get('score'):.2f})."
        
        return {
            "intent": intent,
            "reply": reply,
            "data": result,
            "model_id": "penny-bias-checker"
        }

    # ============================================================
    # 📄 DOCUMENT PROCESSING INTENT (Requires specialized handling)
    # This intent is mainly triggered by file uploads which router.py must handle.
    # ============================================================
    if intent == "document_processing":
        # The actual file processing must happen in router.py due to FastAPI limits.
        return {
            "intent": intent,
            "reply": "Please upload the document (PDF, image) you would like me to process via the document upload endpoint."
        }
    
    # ============================================================
    # 🌤️ WEATHER INTENT (Refined with event logic)
    # ============================================================
    if intent == "weather":
        if lat is None or lon is None:
            return {
                "intent": "weather",
                "reply": "I need your location (latitude/longitude) to get the current weather."
            }
        
        # Use the combined weather + event recommendation function
        result = await get_event_recommendations_with_weather(tenant_id, lat, lon)
        
        # Craft a consolidated reply for the user
        weather_phrase = result.get("weather", {}).get("phrase", "weather information not found.")
        reply_lines = [f"The current weather is: {weather_phrase}."]
        
        if result.get("suggestions"):
            reply_lines.append("\nHere are some weather-optimized event suggestions:")
            reply_lines.extend(result["suggestions"][:3]) # Show top 3

        return {
            "intent": intent,
            "reply": "\n".join(reply_lines),
            "data": result,
            "model_id": "azure-maps"
        }

    # ============================================================
    # 🛠️ TOOL INTENTS (Local Resources, Events, Trash, Transit, etc.)
    # These are delegated to tool_agent.py
    # ============================================================
    tool_intents = ["local_resources", "events"] 
    # The tool agent also handles implicit tools like trash/transit

    if intent in tool_intents or "trash" in message.lower() or "transit" in message.lower():
        tool_response = await handle_tool_request(
            user_input=message, 
            lat=lat, 
            lon=lon
        )
        
        # The reply should summarize the tool output
        reply = tool_response.get("response", "Tool request processed.")
        
        return {
            "intent": intent,
            "reply": reply,
            "data": tool_response,
            "model_id": CORE_MODEL_ID # Core model acts as the router/summarizer here
        }

    # ============================================================
    # 🤖 CORE LLM FALLBACK (Greeting, Help, Unknown)
    # ============================================================
    
    # For simple intents, we use the core LLM for a natural response
    if intent in ["greeting", "help"] or intent == "unknown":
        
        # Construct an instructional prompt for the LLM
        if intent == "greeting":
            prompt = f"The user said: '{message}'. Respond as Penny, welcoming them and asking how you can help."
        elif intent == "help":
             prompt = f"The user asked for help. Give a summary of the services Penny can provide (weather, translation, documents, local resources) and ask what city they need help with."
        else: # unknown
            prompt = f"The user asked: '{message}'. Your intent classifier failed. Provide a helpful, non-committal answer and ask for clarification."

        llm_result = await generate_response(prompt=prompt, max_new_tokens=150)
        
        return {
            "intent": intent,
            "reply": llm_result.get("response", "I am currently unable to generate a response."),
            "data": llm_result,
            "model_id": CORE_MODEL_ID
        }

    # Final fallback for any unhandled intent
    return {
        "intent": "unknown",
        "reply": "I've processed your request but encountered an unhandled scenario. Could you try rephrasing?"
    }