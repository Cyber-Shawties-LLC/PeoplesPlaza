# app/main.py

from fastapi import FastAPI
from app.weather_agent import get_weather_for_location
# 1. UPDATED: Import the APIRouter object instead of a single function
from app.router import router as api_router 
# Removed obsolete import from app.weather

# Initialize the FastAPI app
app = FastAPI(
    title="Penny Backend",
    description="Multilingual civic chatbot with transformer model and Azure Maps integration.",
    version="1.0.0"
)

# ----------------------------------------------------
# ROUTER INCLUSION (Registers all endpoints from router.py)
# ----------------------------------------------------
app.include_router(api_router)


# ----------------------------------------------------
# BASE ROUTES
# ----------------------------------------------------

@app.get("/")
def root():
    """Returns a welcome message."""
    return {"message": "Penny is running! Check /docs for API schema."}

@app.get("/health")
def health():
    """Quick status check for local debugging or Azure health probes."""
    return {"status": "ok"}


# ----------------------------------------------------
# STANDALONE WEATHER ENDPOINT (using the correct weather_agent function)
# ----------------------------------------------------

@app.get("/weather_direct")
async def weather_direct_endpoint(lat: float, lon: float):
    """
    Returns raw, real-time Azure Maps weather for a given location.
    The primary /chat endpoint handles event recommendations.
    """
    # Note: weather_to_event_recommendations is intentionally omitted here;
    # it belongs in the main chat flow, not the raw weather endpoint.
    weather = await get_weather_for_location(lat=lat, lon=lon)
    return {
        "latitude": lat,
        "longitude": lon,
        "weather": weather
    }

# ----------------------------------------------------
# OPTIONAL: Allow running locally with uvicorn
# ----------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )