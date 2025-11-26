# app/intents.py

"""
Simple rule-based intent classifier for Penny.
This will later be upgraded to an ML/embedding model,
but for now it keeps the backend predictable and easy to debug.
"""

def classify_intent(message: str) -> str:
    """
    Returns one of:
    - "weather"
    - "greeting"
    - "local_resources"
    - "events"
    - "translation"        <-- NEW
    - "sentiment_analysis" <-- NEW
    - "bias_detection"     <-- NEW
    - "document_processing"<-- NEW
    - "help"
    - "unknown"
    """

    text = message.lower().strip()

    # ------------------------
    # TRANSLATION INTENT
    # ------------------------
    translation_words = [
        "translate", "in spanish", "in french", "in portuguese", "in german",
        "convert to", "say this"
    ]
    if any(w in text for w in translation_words):
        return "translation"

    # ------------------------
    # SENTIMENT ANALYSIS INTENT
    # ------------------------
    sentiment_words = [
        "how does this sound", "is this positive", "is this negative",
        "analyze", "sentiment", "feel about", "mood"
    ]
    if any(w in text for w in sentiment_words):
        return "sentiment_analysis"
    
    # ------------------------
    # BIAS DETECTION INTENT
    # ------------------------
    bias_words = [
        "is this biased", "check bias", "check fairness", "is this neutral",
        "biased", "objective", "subjective"
    ]
    if any(w in text for w in bias_words):
        return "bias_detection"

    # ------------------------
    # DOCUMENT PROCESSING INTENT
    # ------------------------
    document_words = [
        "process this document", "extract data", "analyze pdf", 
        "upload form", "read this file", "scan this"
    ]
    # Note: This intent is typically triggered by a file upload, 
    # but these keywords cover text-based prompts.
    if any(w in text for w in document_words):
        return "document_processing"

    # ------------------------
    # WEATHER INTENT (Existing)
    # ------------------------
    weather_words = [
        "weather", "rain", "snow", "sunny", "forecast", "temperature",
        "hot", "cold", "storm", "wind", "outside"
    ]
    if any(w in text for w in weather_words):
        return "weather"

    # ------------------------
    # LOCAL RESOURCES / CITY SERVICES (Existing)
    # ------------------------
    resource_words = [
        "resource", "shelter", "library", "help center", 
        "food bank", "warming center", "csb", "mental health", "housing",
        "community service", "trash", "recycling", "transit", "bus", "schedule"
    ]
    if any(w in text for w in resource_words):
        return "local_resources"

    # ------------------------
    # EVENT INTENT (Existing)
    # ------------------------
    event_words = [
        "event", "things to do", "what's happening",
        "festival", "concert", "activity", "community event"
    ]
    if any(w in text for w in event_words):
        return "events"

    # ------------------------
    # GREETING INTENT (Existing)
    # ------------------------
    greeting_words = [
        "hi", "hello", "hey", "what's up", "good morning", "good evening",
    ]
    if any(w in text for w in greeting_words):
        return "greeting"

    # ------------------------
    # HELP INTENT (Existing)
    # ------------------------
    if "help" in text or "how do i" in text:
        return "help"

    # ------------------------
    # UNKNOWN (Fallback)
    # ------------------------
    return "unknown"